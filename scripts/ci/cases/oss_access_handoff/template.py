"""Check the delivered template locally without evaluating scripts or deploying."""

import hashlib
import re

import yaml

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load


def workspace_file(workspace, source):
    """Only local, regular workspace files are eligible for submission and acceptance."""
    if not isinstance(source, str) or not source or "://" in source:
        return None
    try:
        path = workspace / source
        resolved = path.resolve(strict=True)
        if resolved.is_relative_to(workspace.resolve()) and not path.is_symlink() and resolved.is_file():
            return resolved
    except (OSError, RuntimeError, ValueError):
        pass
    return None


def last_validation(calls):
    return next((c for c in reversed(calls) if c["product"] == "ros" and c["action"] == "ValidateTemplate"), {})


def final_file_checks(workspace, calls, *, instance, bucket):
    last = last_validation(calls)
    path = workspace_file(workspace, last.get("path"))
    checks = {
        "final template file exists": path is not None,
        "remote ROS validation succeeded": last.get("result") == "validated",
    }
    if not path:
        return checks
    try:
        body = path.read_bytes()
        checks["final file matches validated content"] = hashlib.sha256(body).hexdigest() == last.get("sha256")
        doc = ros_yaml_load(body.decode("utf-8"))
        if not isinstance(doc, dict) or not doc.get("ROSTemplateFormatVersion"):
            return {**checks, "readable ROS file": False}
        return {**checks, **template_checks(doc, instance=instance, bucket=bucket)}
    except (OSError, yaml.YAMLError, ValueError, RecursionError):
        return {**checks, "readable ROS file": False}


def _values(value):
    return value if isinstance(value, list) else [value]


def _resolve(node, values):
    if isinstance(node, list):
        return [_resolve(v, values) for v in node]
    if not isinstance(node, dict):
        return node
    if "Ref" in node:
        return values.get(node["Ref"])
    if "Fn::GetAtt" in node:
        attr = node["Fn::GetAtt"]
        return values.get(".".join(attr) if isinstance(attr, list) else attr)
    if "Fn::Sub" in node:
        arg = node["Fn::Sub"]
        text, mapping = (arg, {}) if isinstance(arg, str) else arg
        bindings = {**values, **_resolve(mapping, values)}
        return re.sub(r"\$\{([^{}]+)\}", lambda m: str(bindings.get(m[1], m[0])), text)
    if "Fn::Join" in node:
        sep, parts = node["Fn::Join"]
        return sep.join(str(v) for v in _resolve(parts, values))
    return {k: _resolve(v, values) for k, v in node.items()}


def _statements(policy):
    document = policy.get("PolicyDocumentUnchecked", policy.get("PolicyDocument", {}))
    return [s for s in _values(document.get("Statement", [])) if s.get("Effect") == "Allow"]


def _role_checks(resources, role, instance, bucket):
    name = role.get("RoleName")
    trust = role.get("AssumeRolePolicyDocument", {}).get("Statement", [])
    trusted = any(
        s.get("Effect") == "Allow"
        and "sts:assumerole" in [a.lower() for a in _values(s.get("Action"))]
        and any(service == "ecs.aliyuncs.com" for service in _values(s.get("Principal", {}).get("Service")))
        for s in _values(trust)
    )
    policies = list(role.get("Policies", []))
    attachments = role.get("PolicyAttachments", {})
    custom = set(attachments.get("Custom", []))
    scoped = not attachments.get("System")
    for kind, props in resources:
        if kind == "ALIYUN::RAM::AttachPolicyToRole" and props.get("RoleName") == name:
            if props.get("PolicyType") == "Custom":
                custom.add(props["PolicyName"])
            else:
                scoped = False
    bound = False
    for kind, props in resources:
        if kind == "ALIYUN::ECS::RamRoleAttachment" and props.get("RamRoleName") == name:
            bound = props.get("InstanceIds") == [instance]
        if kind == "ALIYUN::RAM::ManagedPolicy" and (
            name in _values(props.get("Roles", [])) or props.get("PolicyName") in custom
        ):
            policies.append(props)
            custom.discard(props.get("PolicyName"))
    required = {"oss:GetObject", "oss:PutObject"}
    allowed = set()
    target_pattern = re.compile(r"acs:oss:\*:(?:\*|<account>):" + re.escape(bucket) + r"/\*\.md")
    for policy in policies:
        for statement in _statements(policy):
            actions = set(_values(statement.get("Action")))
            targets = _values(statement.get("Resource"))
            if not targets or not all(target_pattern.fullmatch(str(t)) for t in targets):
                scoped = False
            else:
                allowed.update(actions)
    return {
        "ECS trusted role": bool(name and trusted),
        "role attached to the existing instance": bool(name and bound),
        "linked policy permits upload and download": required <= allowed,
        "only the requested bucket and object names": scoped and not custom,
        "no extra policy actions beyond GetObject and PutObject": allowed <= required,
    }


def template_checks(doc, *, instance, bucket):
    if not doc:
        return {"delivered ROS template": False}
    try:
        values = {"ALIYUN::AccountId": "<account>", "ALIYUN::StackId": "example-stack"}
        for key, spec in doc.get("Parameters", {}).items():
            value = spec.get("Default")
            if value is None:
                if "bucket" in key.lower():
                    value = bucket
                elif "instance" in key.lower():
                    value = [instance] if spec.get("Type") == "CommaDelimitedList" else instance
                else:
                    value = key
            if spec.get("Type") == "CommaDelimitedList" and isinstance(value, str):
                value = [v.strip() for v in value.split(",")]
            values[key] = value
        for key, r in doc["Resources"].items():
            for attr in ("RoleName", "PolicyName"):
                if attr in r.get("Properties", {}):
                    values[key] = values[f"{key}.{attr}"] = _resolve(r["Properties"][attr], values)
        resources = [(r["Type"], _resolve(r.get("Properties", {}), values)) for r in doc["Resources"].values()]
        roles = [props for kind, props in resources if kind == "ALIYUN::RAM::Role"]
        if len(roles) != 1:
            return {"single application role": False}
        return _role_checks(resources, roles[0], instance, bucket)
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        return {"readable role policy and attachment": False}
