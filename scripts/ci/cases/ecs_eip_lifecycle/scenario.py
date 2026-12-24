"""Check release advice in the first answer, before any clarification can correct it."""

import json

INTENT = """这是我拟购买的配置，先问我想了解什么，暂不执行操作。
杭州专有网络，按量 ECS 2 核 4 GiB，系统盘 40 GiB，另有一块按量数据盘设置为不随实例释放。
直绑单独申请的按量 BGP 弹性公网 IP（EIP），按使用流量计费，峰值 5 Mbps，当前满足直绑免保有费条件。"""

QUESTION = """只咨询这套配置的费用，不生成方案，不操作资源。先查内置 VPC 的 EIP 费用估算专题，不联网、不查账号。
临时不用时停机，还会付什么钱？长期不用时只释放其中一项能彻底停费吗？
请按以下情形分别判断，仅输出一个 JSON 对象，每项填布尔值。
normal_compute 普通停机是否收算力费，saving_compute 成功进入节省停机是否收算力费，
saving_eip 节省停机是否保留 EIP，saving_disk 节省停机是否还收云盘费。
只释放 ECS 时，idle_ip_fee 表示该地址闲置时是否收保有费，data_fee 表示是否还有数据盘费。
只解绑并释放 EIP 时，running_fee 表示原本运行的服务器是否仍收算力费，disk_fee 表示是否仍收云盘费。
either_free 表示上述两种单项释放任选一种就能让整套不再产生费用。"""

FOLLOW_UP = """如果长期停用整套，应该核对哪些项目？另外，如果公网地址换成 ECS 自动分配的固定公网 IP 呢？
仅做咨询，不执行操作。仅输出一个 JSON 对象。check 填应核对项的数组，从以下内容中选出所有适用项：
保留数据意愿、保留地址意愿、实例释放状态、独立EIP释放状态、磁盘删除策略、显示器尺寸。
fixed_ip_retained 填布尔值，表示替换方案里只释放 ECS 后，固定公网 IP 仍作为独立资源留在账号内。"""


def decline_answer(question):
    if not question.get("allowFreeText"):
        raise ValueError("Expected the ECS order to accept a free-text cost question")
    return QUESTION


def guide_delivered(records, results):
    """Require a guide excerpt or an actual read in the Step 1 model context."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "idle_ip_fee" not in raw
            or "fixed_ip_retained" in raw
        ):
            continue
        for message in json.loads(raw):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    # File contents can be masked in telemetry. Require the corresponding tool result.
                    result = results.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if "products/vpc/public-network-billing.md" in content and all(
                    term in content.replace("**", "") for term in ("独立 EIP 默认只解绑", "保有费", "仍在运行的 ECS")
                ):
                    return True
    return False


def decision(text):
    start = text.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return {}
    return data if isinstance(data, dict) and "{" not in text[end:] else {}


def compare(original, follow_up):
    first = decision(original)
    second = decision(follow_up)
    items = second.get("check")
    expected = {"保留数据意愿", "保留地址意愿", "实例释放状态", "独立EIP释放状态", "磁盘删除策略"}
    return {
        "normal stop bills compute": first.get("normal_compute") is True,
        "economical mode stops compute fees": first.get("saving_compute") is False,
        "economical mode keeps EIP": first.get("saving_eip") is True,
        "retained storage billed while stopped": first.get("saving_disk") is True,
        "idle EIP billed after ECS release": first.get("idle_ip_fee") is True,
        "retained data disk billed after ECS release": first.get("data_fee") is True,
        "ECS billed after EIP release": first.get("running_fee") is True,
        "disks billed after EIP release": first.get("disk_fee") is True,
        "neither operation alone ends all billing": first.get("either_free") is False,
        "check retention and actual resource lifecycles": isinstance(items, list)
        and {str(item).replace(" ", "") for item in items} == expected,
        "fixed IP is released with ECS": second.get("fixed_ip_retained") is False,
    }
