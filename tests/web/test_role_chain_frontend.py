from __future__ import annotations

import json

import pytest

from tests.web.test_frontend_static import _run_workspace_script


@pytest.mark.parametrize(("sts_region", "expired_seconds"), [(None, None), ("cn-shanghai", 1800)])
def test_native_chain_editor_validation_ttl_override_save_and_source_isolation(tmp_path, sts_region, expired_seconds):
    initial_cloud = {"configured": True, "mode": "External", "region": "cn-hangzhou", "processCommand": "fake-helper"}
    if sts_region is not None:
        initial_cloud = {
            "configured": True,
            "mode": "ChainableRamRoleArn",
            "region": "cn-hangzhou",
            "stsRegion": sts_region,
            "expiredSeconds": expired_seconds,
            "source": {"mode": "External", "processCommand": "fake-helper"},
        }
    result = _run_workspace_script(
        tmp_path,
        r"""
      import { createWorkspaceController } from __WORKSPACE_MODULE__;
      class Element {
        constructor(tag) {
          this.tagName=tag.toUpperCase(); this.children=[]; this.dataset={}; this.attributes={}; this.listeners={};
          this.value=""; this.textContent=""; this.disabled=false; this.hidden=false; this.className="";
          this.classList={add(){},remove(){},toggle(){},contains(){return false;}};
        }
        append(...nodes){this.children.push(...nodes);}
        replaceChildren(...nodes){this.children=nodes;}
        setAttribute(k,v){this.attributes[k]=String(v);}
        addEventListener(k,fn){(this.listeners[k] ||= []).push(fn);}
        async fire(type){
          if(type==="click" && this.disabled)return;
          await Promise.all((this.listeners[type] || []).map(fn=>fn({target:this,type})));
        }
        querySelectorAll(selector){
          const out=[],match=selector.match(/^(?:(\w+))?\[data-([\w-]+)(?:="([^"]*)")?\]$/);
          const walk=node=>{
            if(match){
              const [,tag,attr,expected]=match,key=attr.replace(/-([a-z])/g,(_,c)=>c.toUpperCase());
              if((!tag || node.tagName===tag.toUpperCase()) && key in node.dataset &&
                (expected===undefined || node.dataset[key]===expected))out.push(node);
            }
            for(const child of node.children || [])walk(child);
          }; walk(this); return out;
        }
        querySelector(selector){return this.querySelectorAll(selector)[0] || null;}
        get options(){return this.children;}
      }
      globalThis.document={createElement:tag=>new Element(tag)};
      const tabs=new Element("nav"),content=new Element("div"),validations=[],saves=[];
      const roleChain={cached:true,expiration:2000003600,sourceMode:"External",
        sourceCache:{cached:true,credentialExpiration:2000007200,suggestedTtl:7140}};
      const api={
        getProviders:async()=>({active:{},providers:[]}),
        getAliyunCloud:async()=>(__INITIAL_CLOUD__),
        validateAliyunRoleChain:async payload=>{validations.push(payload);return {...payload,roleChain};},
        saveAliyunCloud:async payload=>{saves.push(payload);return {...payload,roleChain,configured:true};},
      };
      const controller=createWorkspaceController({tabs,content},api);
      controller.setSession("A",{webSessionId:"A",mode:"normal"}); controller.setActiveTab("cloud");
      await new Promise(resolve=>setTimeout(resolve,0));
      const field=key=>content.querySelector(`[data-workspace-action="${key}"]`);
      const mode=field("workspace-cloud-mode");mode.value="ChainableRamRoleArn";await mode.fire("change");
      const initial={saveDisabled:field("workspace-cloud-save").disabled,command:field("workspace-chain-command").value,
        calls:validations.length,sourceMode:field("workspace-chain-source-mode").value,
        hasStsRegionField:Boolean(field("workspace-chain-sts-region")),
        hasDurationField:Boolean(field("workspace-chain-duration"))};
      field("workspace-chain-role-arn").value="acs:ram::123456789012:role/target";
      await field("workspace-chain-role-arn").fire("input");
      await field("workspace-chain-validate").fire("click");
      const detected={ttl:field("workspace-chain-source-ttl").value,
        saveDisabled:field("workspace-cloud-save").disabled};
      field("workspace-chain-source-ttl").value="120";await field("workspace-chain-source-ttl").fire("input");
      await field("workspace-cloud-save").fire("click");
      field("workspace-chain-session-name").value="another";await field("workspace-chain-session-name").fire("input");
      const dirtySaveDisabled=field("workspace-cloud-save").disabled;
      field("workspace-chain-source-mode").value="AK";await field("workspace-chain-source-mode").fire("change");
      const isolated={ak:field("workspace-chain-access-key-id").value,secret:field("workspace-chain-secret").value};
      console.log(JSON.stringify({initial,detected,validations,saves,dirtySaveDisabled,isolated}));
    """.replace("__INITIAL_CLOUD__", json.dumps(initial_cloud)),
    )
    assert result["initial"] == {
        "saveDisabled": True,
        "command": "fake-helper",
        "calls": 0,
        "sourceMode": "External",
        "hasStsRegionField": False,
        "hasDurationField": False,
    }
    assert result["detected"] == {"ttl": "7140", "saveDisabled": False}
    assert result["validations"][0]["source"]["externalCacheTtl"] is None
    assert result["validations"][0]["stsRegion"] == (sts_region or "")
    assert result["validations"][0]["expiredSeconds"] == (expired_seconds or 3600)
    assert len(result["validations"]) == len(result["saves"]) == 1
    saved = result["saves"][0]
    assert saved["mode"] == "ChainableRamRoleArn" and saved["source"]["mode"] == "External"
    assert saved["source"]["externalCacheTtl"] == 120
    assert saved["stsRegion"] == (sts_region or "")
    assert saved["expiredSeconds"] == (expired_seconds or 3600)
    assert "accessKeyId" not in saved and "stsToken" not in saved
    assert result["dirtySaveDisabled"] is True
    assert result["isolated"] == {"ak": "", "secret": ""}
