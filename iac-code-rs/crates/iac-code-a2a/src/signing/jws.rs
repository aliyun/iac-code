use std::sync::LazyLock;

use base64::engine::general_purpose::{URL_SAFE, URL_SAFE_NO_PAD};
use base64::Engine;
use iac_code_protocol::json::{self, JsonValue};
use prost_reflect::{DescriptorPool, DeserializeOptions, DynamicMessage, MessageDescriptor};
use serde_json::Value;

const MAX_DEPTH: usize = 128;

static AGENT_CARD_DESCRIPTOR: LazyLock<MessageDescriptor> = LazyLock::new(|| {
    DescriptorPool::decode(include_bytes!(concat!(env!("OUT_DIR"), "/a2a_descriptor.bin")).as_ref())
        .expect("compiled A2A descriptors must be valid")
        .get_message_by_name("lf.a2a.v1.AgentCard")
        .expect("compiled A2A descriptors must contain AgentCard")
});

pub(super) fn normalize_agent_card(card: &JsonValue) -> Result<Value, String> {
    // Match Python ParseDict(ignore_unknown_fields=True) + MessageToDict. In
    // particular, proto3 defaults such as AgentExtension.required=false are
    // omitted, while explicitly present optional booleans remain in the card.
    validate_depth(card)?;
    let text = card.to_compact_json();
    let mut deserializer = serde_json::Deserializer::from_str(&text);
    let card = DynamicMessage::deserialize_with_options(
        AGENT_CARD_DESCRIPTOR.clone(),
        &mut deserializer,
        &DeserializeOptions::new().deny_unknown_fields(false),
    )
    .map_err(|error| error.to_string())?;
    serde_json::to_value(card).map_err(|error| error.to_string())
}

pub(super) fn canonicalize_agent_card(card: &JsonValue) -> Result<Vec<u8>, String> {
    let mut value = normalize_agent_card(card)?;
    if let Value::Object(object) = &mut value {
        object.remove("signatures");
    }
    // This pruning is part of a2a-sdk's signing contract, before RFC 8785
    // serialization. Preserve false and zero, but drop null and empty values.
    let cleaned = clean_empty(value).unwrap_or(Value::Null);
    serde_json_canonicalizer::to_vec(&cleaned).map_err(|error| error.to_string())
}

fn clean_empty(value: Value) -> Option<Value> {
    match value {
        Value::Null => None,
        Value::String(value) if value.is_empty() => None,
        Value::Array(values) => {
            let cleaned: Vec<_> = values.into_iter().filter_map(clean_empty).collect();
            (!cleaned.is_empty()).then_some(Value::Array(cleaned))
        }
        Value::Object(values) => {
            let cleaned: serde_json::Map<_, _> = values
                .into_iter()
                .filter_map(|(key, value)| clean_empty(value).map(|value| (key, value)))
                .collect();
            (!cleaned.is_empty()).then_some(Value::Object(cleaned))
        }
        value => Some(value),
    }
}

fn validate_depth(card: &JsonValue) -> Result<(), String> {
    let mut pending = vec![(card, 1)];
    while let Some((value, depth)) = pending.pop() {
        match value {
            JsonValue::Object(_) | JsonValue::Array(_) if depth > MAX_DEPTH => {
                return Err("Agent Card exceeds the maximum nesting depth".to_owned());
            }
            JsonValue::Object(values) => {
                pending.extend(values.values().map(|value| (value, depth + 1)));
            }
            JsonValue::Array(values) => {
                pending.extend(values.iter().map(|value| (value, depth + 1)));
            }
            _ => {}
        }
    }
    Ok(())
}

pub(super) fn without_signature(card: &JsonValue) -> JsonValue {
    let JsonValue::Object(object) = card else {
        return card.clone();
    };
    let mut data = object.clone();
    data.remove("signatures");
    if let Some(JsonValue::Object(metadata)) = data.get_mut("metadata") {
        metadata.remove("iac_code_signature");
        if metadata.is_empty() {
            data.remove("metadata");
        }
    }
    JsonValue::Object(data)
}

pub(super) fn first_signature(card: &JsonValue) -> Option<&JsonValue> {
    let JsonValue::Object(object) = card else {
        return None;
    };
    let Some(JsonValue::Array(signatures)) = object.get("signatures") else {
        return None;
    };
    match signatures.first() {
        Some(JsonValue::Object(_)) => signatures.first(),
        _ => None,
    }
}

pub(super) fn decode_protected_header(value: &str) -> Option<JsonValue> {
    let decoded = base64url_decode(value).ok()?;
    let text = std::str::from_utf8(&decoded).ok()?;
    match json::parse(text).ok()? {
        JsonValue::Object(_) => json::parse(text).ok(),
        _ => None,
    }
}

pub(super) fn string_field<'a>(value: &'a JsonValue, key: &str) -> Option<&'a str> {
    let JsonValue::Object(object) = value else {
        return None;
    };
    object.get(key).and_then(json_string)
}

pub(super) fn json_string(value: &JsonValue) -> Option<&str> {
    match value {
        JsonValue::String(value) => Some(value.as_str()),
        _ => None,
    }
}

pub(super) fn base64url_encode(bytes: &[u8]) -> String {
    URL_SAFE_NO_PAD.encode(bytes)
}

pub(super) fn base64url_decode(value: &str) -> Result<Vec<u8>, base64::DecodeError> {
    URL_SAFE_NO_PAD.decode(value).or_else(|_| {
        let mut padded = value.to_owned();
        while !padded.len().is_multiple_of(4) {
            padded.push('=');
        }
        URL_SAFE.decode(padded)
    })
}
