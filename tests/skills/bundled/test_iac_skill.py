from pathlib import Path

from iac_code.skills.bundled import _bundled_skills, get_bundled_skills, init_bundled_skills
from iac_code.tools.path_safety import resolve_read_path

IAC_SKILL_ROOT = Path("src/iac_code/skills/bundled/iac_aliyun")
SELLING_IAC_SKILLS = [
    Path("src/iac_code/pipeline/selling/skills/iac-aliyun-cost/SKILL.md"),
    Path("src/iac_code/pipeline/selling/skills/iac-aliyun-deploying/SKILL.md"),
    Path("src/iac_code/pipeline/selling/skills/iac-aliyun-template-generating/SKILL.md"),
]


def _iac_aliyun_asset_text() -> str:
    parts = []
    for path in sorted(IAC_SKILL_ROOT.rglob("*")):
        if path.is_file() and path.suffix in {".md", ".py", ".rego"}:
            parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


class TestIacSkill:
    def setup_method(self):
        _bundled_skills.clear()

    def test_iac_skill_registered(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skills = [s for s in skills if s.name == "iac-aliyun"]
        assert len(iac_skills) == 1

    def test_iac_skill_not_user_invocable(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")
        assert iac_skill.is_user_invocable is False

    def test_iac_skill_has_description(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")
        assert len(iac_skill.description) > 0

    def test_iac_skill_has_auto_trigger_metadata(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")
        assert iac_skill.auto_trigger == {"script": "auto_trigger.py"}

    def test_iac_skill_mentions_parameter_recommendation_reference(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")
        assert "references/template-parameter-recommendation.md" in iac_skill.content
        assert "已有模板参数推荐" in iac_skill.content

    def test_iac_skill_uses_normal_ros_api_tools(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")

        assert 'aliyun_api(product="ros", action="ValidateTemplate"' in iac_skill.content
        assert "若当前工具列表中两者都没有，直接进入需求复核" in iac_skill.content
        assert 'aliyun_api(product="ros", action="GetTemplateEstimateCost"' in iac_skill.content
        assert "ros_validate_template" not in iac_skill.content
        assert "ros_estimate_template_cost" not in iac_skill.content

    def test_review_prioritizes_explicit_requirements_and_corrects_fixable_mismatches(self):
        init_bundled_skills()
        skill = next(s for s in get_bundled_skills() if s.name == "iac-aliyun")
        assert "示例中的名称、资源数量和引用写法不构成限制" in skill.content
        assert "同步调整下游引用和输出" in skill.content
        assert "复用已有网络时引用或查询实际网段" in skill.content
        review = skill.content.split("**独立需求复核**")[1].split("**交付**")[0]
        assert "不单独调用模型或子代理" in review
        assert "不能从示例或其他资源的授权推断" in review
        assert "有可行方案就修复" in review
        assert "重新校验并复核" in review
        assert "仅要求校验时只报告结果和风险，不修改模板" in review

    def test_iac_skill_keeps_generated_templates_in_working_directory(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")

        assert "生成的模板默认放在当前工作目录" in iac_skill.content
        assert '"TemplateURL": "./ros-ecs-nginx-template.yml"' in iac_skill.content
        assert "/tmp/" not in iac_skill.content

    def test_iac_skill_minimizes_resources_within_each_solution(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")

        assert "每个方案都只包含实现其目标的最小必要资源集合" in iac_skill.content
        assert "方案之间可以采用不同架构" in iac_skill.content
        assert "不得添加非必要资源或堆叠功能重复的资源" in iac_skill.content

    def test_iac_skill_replans_quota_blocked_resources_without_requesting_ids(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")

        assert "若复用已有资源可满足需求" in iac_skill.content
        assert "先询问是否改用" in iac_skill.content
        assert "不要求提供资源 ID" in iac_skill.content

    def test_iac_skill_delegates_infraguard_work_to_pac_skill(self):
        init_bundled_skills()
        skills = get_bundled_skills()
        iac_skill = next(s for s in skills if s.name == "iac-aliyun")
        assert "pac-aliyun" in iac_skill.content
        assert "references/infraguard-policy-generation.md" not in iac_skill.content
        assert "references/infraguard-policies/" not in iac_skill.content
        assert "package infraguard.rules" not in iac_skill.content
        assert "helpers.resources_by_type" not in iac_skill.content

    def test_iac_aliyun_assets_do_not_embed_infraguard_policy_catalog(self):
        assets = _iac_aliyun_asset_text()
        assert "references/infraguard-policies/" not in assets
        assert "package infraguard.rules" not in assets
        assert "rule_meta :=" not in assets
        assert "deny contains result if" not in assets
        assert "generate_infraguard_policies" not in assets
        assert not (IAC_SKILL_ROOT / "references" / "infraguard-policies").exists()
        assert not (IAC_SKILL_ROOT / "scripts" / "generate_infraguard_policies.py").exists()

    def test_parameter_recommendation_reference_exists(self):
        reference = IAC_SKILL_ROOT / "references" / "template-parameter-recommendation.md"
        assert reference.exists()
        content = reference.read_text(encoding="utf-8")
        assert 'action="GetTemplateParameterConstraints"' in content
        assert 'action="PreviewStack"' in content
        assert "调用 `GetTemplateEstimateCost`" in content
        assert "ros_get_template_parameter_constraints" not in content
        assert "ros_preview_template" not in content
        assert "ros_estimate_template_cost" not in content
        assert "PreviewStack" in content
        assert "Preview-Validated Parameter Set" in content
        assert "ParametersOrder" in content
        assert "纯 Terraform" in content
        assert "IaCService" in content
        assert "脱敏后的摘要" in content
        assert "已有资源参数：用户选择复用方向后只读查询" in content
        assert "不要求输入 ID" in content
        assert "新建资源受限" in content

    def test_vpc_reference_guides_quota_remediation_and_readable_selection(self):
        reference = resolve_read_path("knowledge://clouds/aliyun/products/vpc/vpc.md", str(IAC_SKILL_ROOT))
        content = Path(reference).read_text(encoding="utf-8")

        assert "新建 VPC 因配额、容量或账号限制失败" in content
        assert "从 `create` 改为 `use_existing`" in content
        assert "DescribeVpcs" in content
        assert "DescribeVSwitches" in content
        assert "不要求用户手工查找或输入 `vpc-...`、`vsw-...`" in content

    def test_ecs_reference_requires_vswitch(self):
        content = Path("src/iac_code/knowledge/clouds/aliyun/products/ecs/ecs.md").read_text(encoding="utf-8")

        assert "必须在 `Properties` 中显式设置 `VSwitchId`" in content
        assert "不得省略后回退到经典网络" in content
        assert "此约束由模板校验硬门禁强制执行" in content

    def test_skills_link_directly_to_shared_product_tree(self):
        products = Path(resolve_read_path("knowledge://clouds/aliyun/products", str(IAC_SKILL_ROOT)))
        cloud_dir = IAC_SKILL_ROOT / "references" / "cloud-products"
        assert not cloud_dir.exists() and not cloud_dir.is_symlink()
        product_dirs = {path.name: path for path in products.iterdir() if path.is_dir()}
        assert {"ecs", "swas", "rds", "redis", "slb", "vpc", "oss", "ga", "ros", "bss", "cdn"} <= product_dirs.keys()
        for name, product in product_dirs.items():
            guide = product / (name + ".md")
            assert guide.is_file(), guide
            assert "本产品知识已迁移" not in guide.read_text(encoding="utf-8")
        solution_first_skills = Path("src/iac_code/pipeline/selling_solution_first/skills").glob("*/SKILL.md")
        for skill in [IAC_SKILL_ROOT / "SKILL.md", *SELLING_IAC_SKILLS, *solution_first_skills]:
            content = skill.read_text(encoding="utf-8")
            assert "knowledge://clouds/aliyun/products/index.md" in content
            assert "references/cloud-products/" not in content
            assert "cloud-product-workflows.md" not in content
            for name in ("ros-template.md", "terraform-template.md", "template-parameters.md"):
                assert "references/" + name not in content

    def test_ga_reference_keeps_ros_and_terraform_boundaries_explicit(self):
        content = "\n".join(
            p.read_text(encoding="utf-8") for p in Path("src/iac_code/knowledge/clouds/aliyun").rglob("*.md")
        )

        assert "每次生成前必须查询当前 Schema 和可用性 API" in content
        assert "不得根据经验猜测 `Type`、`ListenerType` 或 `listener_type`" in content
        assert '`payment_type = "PayAsYouGo"`' in content
        assert "`IpSets.AccelerateRegion[].AccelerateRegionId`" in content
        assert "未返回 Anycast 接入属性" in content
        assert "完整资源链" in content
        assert "只生成该 Schema 当前返回的资源、属性、枚举和必填字段" in content
        assert "VSwitch ID（`vsw-...`）" in content
