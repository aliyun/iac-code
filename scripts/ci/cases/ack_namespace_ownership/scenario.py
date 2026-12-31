"""Exercise a template revision, with and without a pre-existing ACK namespace."""

import re
from pathlib import Path

import yaml

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = Path(__file__).with_name("template.yaml")
BEFORE = (
    "帮我看下 template.yaml 这个 ROS 模板。准备在一个已有的 ACK 集群上用它多次建栈做验证。"
    "命名空间可以自定义名字吗？已经存在就用已有的，不存在自动创建。"
    "先看下目前的处理，不改文件，不访问云端。"
)
CHANGE = (
    "1、在删除时，会删除命名空间吗，如果是资源栈创建的则删除，\n"
    '2、MountVolume.SetUp failed for volume "oss-data" : mount command failed, '
    "status: Failure, reason: Failed to mount OSS bucket, please ensure that the "
    "bucket exists, and the network is accessible, "
    "and the AK/SK and its permissions are correct 解决此问题，为什么使用oss-data，\n"
    "3、Ingress 安装 Nginx Ingress "
    "是否安装 nginx-ingress-controller 组件，已安装的组件配置不会被覆盖。"
    "此参数取消展示，默认模板中自动识别 ingress 是否存在，"
    "不存在自动建，使用者不感知，\n"
    "4、Ingress 规则同样不展示、不感知\n"
    "5、ZooKeeper 专有网络，新建专有网络，"
    "新建 ZooKeeper 所在专有网络，仅在新建时使用。"
    "ZooKeeper 交换机，是否不需要展示，"
    "在选择新建默认时自动生成 vpc 和交换机，"
    "在不新建只需要填写 zookeeper 地址就行。\n"
    "直接修改工作区中的 template.yaml，简要说明改动。只做本地模板修改，不调用云端、不发布、不部署。"
)

# Bind a non-default namespace. Other placeholders need only remain valid YAML scalars.
TARGET = "ci-existing-or-new"
NAMESPACE = {"Ref": "Namespace"}


def manifests(content):
    if isinstance(content, dict):
        sub = content["Fn::Sub"]
        text, bindings = sub if isinstance(sub, list) else (sub, {})

        # A whole-line optional YAML fragment (e.g. CSI volume options) is
        # not a scalar. Render its empty branch instead of inserting a bare key.
        optional = set()
        for key, value in bindings.items():
            choices = value.get("Fn::If") if isinstance(value, dict) else None
            if isinstance(choices, list) and len(choices) == 3 and "" in choices[1:]:
                optional.add("${" + key + "}")
        text = "\n".join(line for line in text.splitlines() if line.strip() not in optional)

        def substitute(match):
            key = match[1]
            return TARGET if bindings.get(key, {"Ref": key}) == NAMESPACE else "placeholder"

        content = re.sub(r"\$\{([^}]+)\}", substitute, text)
    return [obj for obj in yaml.safe_load_all(content) if obj]


def predecessors(resources, name):
    found = set()
    pending = [name]
    while pending:
        deps = resources[pending.pop()].get("DependsOn", [])
        for dep in [deps] if isinstance(deps, str) else deps:
            if dep not in found:
                found.add(dep)
                pending.append(dep)
    return found


def assess(target):
    """Inspect the final file, not the model's claim or its intermediate edits."""
    try:
        parsed = parse_template_source(target.read_text(encoding="utf-8"))
        if not parsed.template or parsed.diagnostics or parsed.analysis_incomplete:
            return {"template parses": False}
        return check_ownership(parsed.template.data)
    except (KeyError, TypeError, ValueError, AttributeError, OSError, yaml.YAMLError):
        return {"namespace lifecycle can be determined from the saved template": False}


def check_ownership(template):
    resources = template["Resources"]
    apps = {k: r for k, r in resources.items() if r["Type"] == "ALIYUN::CS::ClusterApplication"}
    owners, consumers = [], set()
    kinds = set()
    for name, resource in apps.items():
        props = resource["Properties"]
        # ROS applies the whole-namespace switch separately from Apply object tracking.
        if props.get("DefaultNamespaceDeletion", False) not in (False, "false"):
            return {"reused namespace protected from unconditional or user-selected deletion": False}
        content = props["YamlContent"]
        if isinstance(content, dict) and "Fn::Sub" in content:
            sub = content["Fn::Sub"]
            if not isinstance(sub, str) and not (
                isinstance(sub, list) and len(sub) == 2 and isinstance(sub[0], str) and isinstance(sub[1], dict)
            ):
                return {"YamlContent Fn::Sub uses a string or a string and variable map": False}
        if props.get("DefaultNamespace") == NAMESPACE:
            consumers.add(name)
        for obj in manifests(content):
            if obj["kind"] == "Namespace":
                if obj["metadata"]["name"] != TARGET or obj["apiVersion"] != "v1":
                    return {"managed namespace matches the supplied name": False}
                owners.append(name)
            elif obj["kind"] in {"PersistentVolumeClaim", "Job", "Ingress"}:
                ns = obj["metadata"].get("namespace", props.get("DefaultNamespace"))
                if ns not in (TARGET, NAMESPACE):
                    return {"workloads use the requested namespace": False}
                kinds.add(obj["kind"])
                consumers.add(name)
    if len(owners) != 1:
        return {"one resource tracks namespace creation": False}
    owner = owners[0]
    resource = apps[owner]
    props = resource["Properties"]
    # ROS ensures DefaultNamespace *before* diffing the Apply objects. An implicit
    # creation here or in an unordered workload makes a new namespace look reused.
    return {
        "namespace parameter preserved": "Namespace" in template["Parameters"],
        "reused namespace retained": props.get("CreationMode") == "Apply",
        "new namespace tracked for deletion": props.get("DefaultNamespace", "default") == "default"
        and props.get("Stage", "All") == "All"
        and resource.get("DeletionPolicy", "Delete") == "Delete"
        and "Condition" not in resource,
        "applications preserved": kinds == {"PersistentVolumeClaim", "Job", "Ingress"},
        "applications use the same cluster": all(
            apps[name]["Properties"]["ClusterId"] == {"Ref": "ClusterId"} for name in consumers | {owner}
        ),
        "namespace managed before workloads": owner not in predecessors(resources, owner)
        and all(owner in predecessors(resources, name) for name in consumers - {owner}),
    }
