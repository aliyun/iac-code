from __future__ import annotations

from tests.web.test_frontend_static import _run_workspace_script


def test_external_form_explicit_validation_auto_ttl_manual_edit_and_command_change(tmp_path):
    output = _run_workspace_script(
        tmp_path,
        r"""
      import { createWorkspaceController } from __WORKSPACE_MODULE__;
      let replacements = 0;
      class Element {
        constructor(tagName) {
          this.tagName = tagName.toUpperCase();
          this.children = []; this.dataset = {}; this.attributes = {}; this.listeners = {};
          this.value = ""; this.textContent = ""; this.checked = false; this.disabled = false;
          this.hidden = false; this.className = "";
          this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } };
        }
        append(...children) { this.children.push(...children); }
        replaceChildren(...children) { this.children = children; replacements++; }
        setAttribute(name, value) { this.attributes[name] = String(value); }
        addEventListener(type, handler) { (this.listeners[type] ||= []).push(handler); }
        async fire(type) {
          if (type === "click" && this.disabled) return;
          await Promise.all((this.listeners[type] || []).map(handler => handler({ type, target: this })));
        }
        querySelectorAll(selector) {
          const matches = [];
          const pattern = selector.match(/^(?:(\w+))?\[data-([\w-]+)(?:="([^"]*)")?\]$/);
          const visit = node => {
            if (pattern) {
              const [, tag, attr, expected] = pattern;
              const key = attr.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
              if ((!tag || node.tagName === tag.toUpperCase()) && key in node.dataset &&
                  (expected === undefined || node.dataset[key] === expected)) matches.push(node);
            }
            for (const child of node.children || []) visit(child);
          };
          visit(this);
          return matches;
        }
        querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
        get options() { return this.children; }
      }
      globalThis.document = { createElement: tag => new Element(tag) };
      const tabs = new Element("nav"), content = new Element("div");
      const validations = [], saves = [];
      const cache = { cached: true, suggestedTtl: 7140, effectiveTtl: 7140,
        credentialExpiration: 2000007200, cachedUntil: 2000007140 };
      const api = {
        getProviders: async () => ({ active: {}, providers: [] }),
        getAliyunCloud: async () => ({ configured: true, mode: "External", region: "cn-hangzhou",
          processCommand: "fake-helper", externalCacheTtl: null, externalCache: { cached: false } }),
        validateAliyunExternal: async payload => {
          validations.push(payload);
          return { mode: "External", processCommand: payload.processCommand, externalCache: cache };
        },
        saveAliyunCloud: async payload => {
          saves.push(payload);
          return { ...payload, configured: true, externalCache: cache };
        },
      };
      const controller = createWorkspaceController({ tabs, content }, api);
      controller.setSession("A", { webSessionId: "A", mode: "normal" });
      controller.setActiveTab("cloud");
      await new Promise(resolve => setTimeout(resolve, 0));
      const field = action => content.querySelector(`[data-workspace-action="${action}"]`);
      const save = field("workspace-cloud-save");
      const command = field("workspace-cloud-external-command");
      const ttl = field("workspace-cloud-external-ttl");
      const ttlSource = () => content.querySelector('[data-workspace-field="external-ttl-source"]').textContent;
      const hasAutoCheckbox = field("workspace-cloud-external-auto-ttl") !== null;
      const cachedUntil = () => {
        const visit = node => {
          if (node.tagName === "LABEL" && node.children[0]?.textContent === "Cached until") {
            return node.children[1].textContent;
          }
          for (const child of node.children || []) {
            const value = visit(child);
            if (value) return value;
          }
          return null;
        };
        return visit(content);
      };
      const initial = { validationCalls: validations.length, saveDisabled: save.disabled, ttl: ttl.value };
      await field("workspace-cloud-external-validate").fire("click");
      const detected = { ttl: ttl.value, source: ttlSource(), saveDisabled: save.disabled };
      ttl.value = "120";
      await ttl.fire("input");
      const shortenedCache = cachedUntil() === new Date(2000000120 * 1000).toLocaleString();
      ttl.value = "10000";
      await ttl.fire("input");
      const cappedCache = cachedUntil() === new Date(2000007140 * 1000).toLocaleString();
      await field("workspace-cloud-external-validate").fire("click");
      const revalidatedTtl = ttl.value;
      await save.fire("click");
      const manual = { ttl: ttl.value, source: ttlSource() };
      const beforeTyping = replacements;
      command.value = "changed-helper";
      await command.fire("input");
      const afterChange = { saveDisabled: save.disabled, validationCalls: validations.length };
      console.log(JSON.stringify({ initial, detected, manual, afterChange, validations, saves,
        shortenedCache, cappedCache, hasAutoCheckbox, revalidatedTtl,
        typingKeptInput: replacements === beforeTyping }));
    """,
    )
    assert output["initial"] == {"validationCalls": 0, "saveDisabled": True, "ttl": "3600"}
    assert output["detected"] == {
        "ttl": "7140",
        "source": "Detected from credential expiry (with a 60-second margin).",
        "saveDisabled": False,
    }
    assert output["manual"] == {"ttl": "10000", "source": "Custom TTL; limited by credential expiry."}
    assert output["afterChange"] == {"saveDisabled": True, "validationCalls": 2}
    assert output["hasAutoCheckbox"] is False
    assert output["revalidatedTtl"] == "10000"
    assert output["shortenedCache"] and output["cappedCache"] and output["typingKeptInput"]
    assert output["validations"][0]["externalCacheTtl"] is None
    saved = output["saves"][0]
    assert saved["processCommand"] == "fake-helper"
    assert saved["externalCacheTtl"] == 10000
    assert saved["accessKeyId"] == saved["accessKeySecret"] == saved["stsToken"] == ""
