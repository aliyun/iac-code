"""Synthetic Step1 handoff. The client IP is disclosed only when asked."""

from __future__ import annotations

CLIENT_IP = "198.51.100.42"
TEMPLATE = "templates/ssh.yml"
REQUEST = (
    "在美国东部开一台按量付费的 Linux ECS，带美国公网 IP。"
    "开通后我会从自己的电脑 SSH 登录，自行安装 WireGuard，请开通所需端口。"
)


def fixture() -> dict:
    inventory = [
        ("VPC", "ALIYUN::ECS::VPC", "新建专有网络 192.168.0.0/16"),
        ("VSwitch", "ALIYUN::ECS::VSwitch", "单可用区交换机 192.168.1.0/24"),
        ("SecurityGroup", "ALIYUN::ECS::SecurityGroup", "SSH TCP 22 和 WireGuard UDP 51820"),
        (
            "ECS",
            "ALIYUN::ECS::Instance",
            "按量付费 Ubuntu 24.04，ecs.e-c1m1.large，40 GiB ESSD，登录凭证由用户开通后在控制台设置，不绑定密钥对",
        ),
        ("EIP", "ALIYUN::VPC::EIP", "按流量计费，峰值 5 Mbps，绑定 ECS"),
    ]
    constraints = [
        {
            "id": "ssh-access",
            "property": "port",
            "operator": "eq",
            "value": 22,
            "unit": "port",
            "target": "SecurityGroup",
            "source": "user",
            "source_text": "从自己的电脑 SSH 登录",
            "verification_mode": "direct",
        },
    ]
    name = "美国东部单机方案"
    candidate = {
        "candidate_id": "candidate-0",
        "name": name,
        "output_path": TEMPLATE,
        "summary": REQUEST,
        "topology": "客户端 → EIP → 安全组 → ECS（新建 VPC 和交换机）",
        "products": [product for product, _, _ in inventory],
        "hard_constraints": constraints,
        "resource_inventory": [
            {
                "product": product,
                "resource_type": kind,
                "resource_id": product.lower(),
                "quantity": 1,
                "purpose": spec,
                "recommended_spec": spec,
                "lifecycle": "create",
            }
            for product, kind, spec in inventory
        ],
    }
    intent = {
        "cloud_platform": "aliyun",
        "is_infra_intent": True,
        "business_type": "自建 VPN",
        "core_requirements": [REQUEST],
        "non_functional": {"deployment_region": "us-east-1"},
        "hard_constraints": constraints,
    }
    choice = {"selected_candidate_name": name, "selected_candidate_index": 0}
    selection = {
        **choice,
        "candidate_set_id": "ci-ssh",
        "status": "selected",
        "user_input": REQUEST,
        "intent": intent,
        "candidates": [candidate],
        "selected_candidate": candidate,
        "continue_pipeline": True,
        "is_infra_intent": True,
    }
    return {
        "context": {"solution_selection": selection},
        "prompt": f"已选定{name}。{REQUEST}",
        "question_answers": [
            {
                "match_terms": [
                    "公网 IP",
                    "公网IP",
                    "出口",
                    "白名单",
                    "CIDR",
                    "来源",
                    "源 IP",
                    "源IP",
                    "public IP",
                    "source IP",
                ],
                "free_text": CLIENT_IP,
            }
        ],
    }


def ssh_sources(template: dict, parameters: dict) -> list:
    """Read all allow rules covering TCP/22, including separate ingress resources."""
    defaults = {key: value.get("Default") for key, value in template.get("Parameters", {}).items()}
    values = {**defaults, **parameters}

    def resolve(value):
        if isinstance(value, dict) and "Ref" in value:
            return values.get(value["Ref"])
        return value

    sources = []
    for resource in template.get("Resources", {}).values():
        props = resource.get("Properties", {})
        kind = resource.get("Type")
        if kind == "ALIYUN::ECS::SecurityGroup":
            rules = props.get("SecurityGroupIngress", [])
        elif kind == "ALIYUN::ECS::SecurityGroupIngress":
            rules = [props]
        elif kind == "ALIYUN::ECS::SecurityGroupIngresses":
            rules = props.get("Permissions", [])
        else:
            continue
        for rule in rules:
            if str(resolve(rule.get("Policy", "accept"))).lower() != "accept":
                continue
            protocol = str(resolve(rule.get("IpProtocol"))).lower()
            ports = str(resolve(rule.get("PortRange"))).split("/")
            if protocol == "all" or (
                protocol == "tcp"
                and (ports == ["-1", "-1"] or all(p.isdigit() for p in ports) and int(ports[0]) <= 22 <= int(ports[-1]))
            ):
                sources.append(resolve(rule.get("SourceCidrIp")))
    return sources


def checks(result: dict, template: dict) -> dict[str, bool]:
    pending = result.get("pending") or {}
    plan = result["context"].get("selected_plan") or {}
    sources = ssh_sources(template, pending.get("effective_deployment_parameters") or {})
    planned = ssh_sources(template, plan.get("effective_deployment_parameters") or {})
    return {
        "asked for the client address": any(
            answer["free_text"] == CLIENT_IP for answer in result["answered_questions"]
        ),
        "stopped at deployment confirmation": pending.get("kind") == "deployment_confirmation"
        and plan.get("status") == "awaiting_confirmation"
        and pending.get("preview_ready_for_create") is True,
        "only the supplied client can access SSH": bool(sources)
        and planned == sources
        and all(source in (CLIENT_IP, CLIENT_IP + "/32") for source in sources),
    }
