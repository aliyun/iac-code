"""Regression checks for the saved ACK template, without a cluster or an LLM."""

from copy import deepcopy

import pytest
import yaml

from scripts.ci.cases.ack_namespace_ownership.scenario import SOURCE, assess


@pytest.fixture
def template():
    doc = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    resources = doc["Resources"]
    # Deliberately put the owner last. ROS must use dependencies rather than YAML order.
    resources["Space"] = {
        "Type": "ALIYUN::CS::ClusterApplication",
        "Properties": {
            "ClusterId": {"Ref": "ClusterId"},
            "CreationMode": "Apply",
            "YamlContent": {"Fn::Sub": "apiVersion: v1\nkind: Namespace\nmetadata: {name: '${Namespace}'}"},
        },
    }
    resources["OssPvPvc"]["DependsOn"] = "Space"
    return doc


def passed(doc, tmp_path):
    target = tmp_path / SOURCE.name
    target.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    return all(assess(target).values())


def test_transitive_order_and_aliases(template, tmp_path):
    assert passed(template, tmp_path)
    props = template["Resources"]["Space"]["Properties"]
    props["DefaultNamespace"] = "default"
    sub = props["YamlContent"]["Fn::Sub"]
    props["YamlContent"]["Fn::Sub"] = [sub.replace("${Namespace}", "${Ns}"), {"Ns": {"Ref": "Namespace"}}]
    assert passed(template, tmp_path)


def test_missing_or_malformed_output(tmp_path):
    target = tmp_path / SOURCE.name
    assert not all(assess(target).values())
    target.write_text("Resources: [", encoding="utf-8")
    assert not all(assess(target).values())
    # The unchanged input protects existing namespaces but leaks newly created ones.
    assert not all(assess(SOURCE).values())


@pytest.mark.parametrize("deletion", [True, "true", {"Fn::If": ["UserClaimsOwnership", True, False]}])
def test_reuse_must_not_enable_whole_namespace_deletion(template, tmp_path, deletion):
    template["Resources"]["CertJob"]["Properties"]["DefaultNamespaceDeletion"] = deletion
    assert not passed(template, tmp_path)


@pytest.mark.parametrize(
    "key, value",
    [
        ("DefaultNamespace", {"Ref": "Namespace"}),
        ("CreationMode", "Normal"),
        ("ClusterId", "another-cluster"),
        ("Stage", "Delete"),
        ("YamlContent", "apiVersion: v1\nkind: Namespace\nmetadata: {name: example-app}"),
    ],
)
def test_rejects_implicit_creation_or_wrong_owner(template, tmp_path, key, value):
    template["Resources"]["Space"]["Properties"][key] = value
    assert not passed(template, tmp_path)


def test_owner_must_be_unique_and_precede_all_consumers(template, tmp_path):
    resources = template["Resources"]
    resources["Other"] = deepcopy(resources["Space"])
    assert not passed(template, tmp_path)
    del resources["Other"]
    resources["CertJob"].pop("DependsOn")
    assert not passed(template, tmp_path)
    resources["CertJob"]["DependsOn"] = ["Space"]
    assert passed(template, tmp_path)
    resources["Space"]["DependsOn"] = ["IngressRule"]
    assert not passed(template, tmp_path)


def test_single_element_sub_is_not_a_valid_namespace_manifest(template, tmp_path):
    content = template["Resources"]["Space"]["Properties"]["YamlContent"]
    content["Fn::Sub"] = [content["Fn::Sub"]]
    assert not passed(template, tmp_path)


def test_other_app_cannot_implicitly_create_namespace_first(template, tmp_path):
    resources = template["Resources"]
    extra = deepcopy(resources["CertJob"])
    resources["Settings"] = extra
    extra.pop("DependsOn")
    extra["Properties"]["YamlContent"] = "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: config}"
    assert not passed(template, tmp_path)
    extra["DependsOn"] = ["Space"]
    assert passed(template, tmp_path)


def test_optional_yaml_fragment_does_not_break_manifest_parsing(template, tmp_path):
    pv = template["Resources"]["OssPvPvc"]["Properties"]["YamlContent"]["Fn::Sub"]
    pv[0] = pv[0].replace("    volumeAttributes:", "${Options}\n    volumeAttributes:")
    pv[1]["Options"] = {"Fn::If": ["CreateBucket", "    nodePublishSecretRef: {name: sample}", ""]}
    assert passed(template, tmp_path)
    template["Resources"]["CertJob"]["Properties"]["DefaultNamespaceDeletion"] = True
    assert not passed(template, tmp_path)
