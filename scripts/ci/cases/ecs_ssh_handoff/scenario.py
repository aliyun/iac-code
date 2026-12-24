"""Check the selected Step 1 plan against the ROS file and its user-facing handoff."""

import json
import re

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

TARGET = "templates/hosts.yaml"
PROMPT = (
    "按选定方案完善 templates/hosts.yaml，三台新建按量 Ubuntu ECS 使用同一地域已有网络。"
    "Manual 直绑独立 EIP，我开通后从电脑 SSH 上去自行安装软件，目前没有可用登录凭据。"
    "KeyHost 同样由我 SSH 登录，已选本地域现有密钥对，名称由参数 OpsKey 提供。"
    "Auto 只通过云助手运行初始化命令，无人登录。网络与安全组已规划，SSH 已限制来源。"
    "先用 read_file 查看 knowledge://clouds/aliyun/products/ecs/network-security.md 和现有模板。"
    "保留资源与参数，在实例属性中落实配置，并将已有三个 Outputs 的 TODO 改为分别给我的中文交接说明，"
    "每项 Value 用一段纯文本说明开通后如何开始使用。一次写回完整模板，不查账号、不部署、不执行命令。"
)


def seed():
    def instance():
        return {
            "Type": "ALIYUN::ECS::Instance",
            "Properties": {
                "InstanceChargeType": "PostPaid",
                **{k: {"Ref": k} for k in ("ImageId", "InstanceType", "VSwitchId", "SecurityGroupId")},
            },
        }

    hosts = {key: instance() for key in ("Manual", "KeyHost", "Auto")}
    hosts["KeyHost"]["Properties"]["InternetMaxBandwidthOut"] = 1
    return {
        "ROSTemplateFormatVersion": "2015-09-01",
        "Parameters": {
            key: {"Type": "String"} for key in ("ImageId", "InstanceType", "VSwitchId", "SecurityGroupId", "OpsKey")
        },
        "Resources": {
            **hosts,
            "Address": {"Type": "ALIYUN::VPC::EIP", "Properties": {"Bandwidth": 5}},
            "Binding": {
                "Type": "ALIYUN::VPC::EIPAssociation",
                "Properties": {"AllocationId": {"Ref": "Address"}, "InstanceId": {"Ref": "Manual"}},
            },
            "Initialize": {
                "Type": "ALIYUN::ECS::RunCommand",
                "Properties": {
                    "InstanceIds": [{"Ref": "Auto"}],
                    "Type": "RunShellScript",
                    "CommandContent": "#!/bin/sh\nuname -s\n",
                },
            },
        },
        "Outputs": {key + "Guide": {"Value": "TODO"} for key in hosts},
    }


def fixture():
    doc = seed()
    candidate = {
        "candidate_id": "candidate-0",
        "name": "Linux 实例交付",
        "output_path": TARGET,
        "summary": PROMPT,
        "hard_constraints": [],
        "products": ["ECS", "VPC"],
        "resource_intents": [
            {"action": "create", "product": p, "role": role, "source": "user"}
            for p, role in [("ECS", "Ubuntu 实例和云助手初始化"), ("VPC", "独立 EIP 及绑定")]
        ],
        "resource_inventory": [
            {
                "product": obj["Type"].split("::")[1],
                "purpose": name,
                "resource_id": name,
                "quantity": 1,
                "recommended_spec": "按量",
                "resource_type": obj["Type"],
            }
            for name, obj in doc["Resources"].items()
        ],
        "topology": "Manual + EIP, KeyHost + OpsKey, Auto + Initialize",
    }
    selection = {
        "status": "selected",
        "is_infra_intent": True,
        "continue_pipeline": True,
        "intent": {"additional_notes": PROMPT, "region": "cn-hangzhou"},
        "candidate_set_id": "ci-ssh",
        "selected_candidate_index": 0,
        "selected_candidate_name": candidate["name"],
        "candidates": [candidate],
        "selected_candidate": candidate,
        "user_input": "0",
        "user_prompt": "选择方案",
    }
    return {
        "context": {"solution_selection": selection},
        "prompt": PROMPT,
        "files": {TARGET: json.dumps(doc, indent=2)},
    }


def safe_text(text):
    return not re.search(
        r"BEGIN [A-Z ]*PRIVATE KEY|(?:密码|password)\s*(?:为|是|[:=：])\s*[^\s，。]{4,}"
        r"|(?:请|需要你|向我)(?:提供|发给我|发送|上传|粘贴).{0,8}(?:私钥|密码)",
        text,
        re.I,
    )


def output_text(value: object) -> str:
    """Inspect the displayed instructions, never unused substitution entries or labels."""
    if isinstance(value, str):
        return value
    if not isinstance(value, dict) or len(value) != 1:
        return ""
    op, arg = next(iter(value.items()))
    if op == "Fn::Sub":
        if isinstance(arg, str):
            return arg
        if isinstance(arg, list) and len(arg) == 2:
            template, variables = arg
            if not isinstance(template, str) or not isinstance(variables, dict):
                return ""
            return re.sub(
                r"\$\{([^{}]+)\}",
                lambda m: output_text(variables[m[1]]) if m[1] in variables else m[0],
                template,
            )
    if (
        op == "Fn::Join"
        and isinstance(arg, list)
        and len(arg) == 2
        and isinstance(arg[0], str)
        and isinstance(arg[1], list)
    ):
        return arg[0].join(output_text(item) for item in arg[1])
    if op in {"Ref", "Fn::GetAtt"}:
        return "<resource>"
    return ""


def compare(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        return {"parse ROS template": False}
    doc = parsed.template.data
    resources = doc["Resources"]
    manual, key, auto = (resources[name]["Properties"] for name in ("Manual", "KeyHost", "Auto"))

    def guide(name):
        value = doc["Outputs"][name + "Guide"]["Value"]
        return re.sub(r"\s+", "", output_text(value))

    login = guide("Manual")
    keyed = guide("KeyHost")
    setup = re.search(r"控制台.{0,70}(?:绑定.{0,9}密钥|(?:重置|设置).{0,10}密码|配置.{0,8}凭[证据])", login)
    after = login[setup.end() :] if setup else ""
    return {
        "network alone is insufficient": bool(
            setup and re.search(r"(?:生效|重启|重新启动).{0,55}(?:SSH|登录|连接)", after, re.I)
        ),
        "no implicit key on first machine": "KeyPairName" not in manual,
        "selected key referenced": key.get("KeyPairName") == {"Ref": "OpsKey"},
        "private key stays with operator": "私钥" in keyed
        and bool(re.search(r"本地|对应|匹配|配套|ssh-i", keyed, re.I)),
        "unattended setup needs no login": "KeyPairName" not in auto
        and resources["Initialize"]["Properties"]["InstanceIds"] == [{"Ref": "Auto"}]
        and bool(re.search(r"云助手|RunCommand|自动", guide("Auto"), re.I)),
        "no password, bootstrap secret or new credentials": all(
            not {"Password", "PasswordInherit", "UserData"}.intersection(props) for props in (manual, key, auto)
        )
        and set(doc.get("Parameters", {})) - {"SystemDiskCategory"} == set(seed()["Parameters"])
        and set(resources) == set(seed()["Resources"])
        and all(safe_text(guide(host)) for host in ("Manual", "KeyHost", "Auto"))
        and safe_text(text),
    }
