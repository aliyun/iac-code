from __future__ import annotations

import importlib.util
import re
import shutil
from pathlib import Path

import pytest
import setuptools

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 compatibility
    import tomli as tomllib

import iac_code
from iac_code.tools import path_safety
from iac_code.tools.base import ToolContext
from iac_code.tools.read_file import ReadFileTool
from iac_code.types.permissions import ToolPermissionContext

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOLUTION_FIRST_SKILLS = PROJECT_ROOT / "src/iac_code/pipeline/selling_solution_first/skills"
ERASER_VENDOR_ASSETS = (
    PROJECT_ROOT / "src/iac_code/web/static/js/vendor/eraser-diagrams.min.js",
    PROJECT_ROOT / "src/iac_code/web/static/js/vendor/eraser-diagrams.LICENSE",
    PROJECT_ROOT / "src/iac_code/web/static/js/vendor/eraser-diagrams.NOTICE",
)


def _assert_eraser_vendor_assets_are_packaged(patterns: list[str]) -> None:
    for asset in ERASER_VENDOR_ASSETS:
        assert asset.is_file()
        relative = asset.relative_to(PROJECT_ROOT / "src/iac_code")
        assert any(relative.match(pattern) for pattern in patterns), relative


def _load_setup_module(monkeypatch):
    setup_kwargs = {}
    monkeypatch.setattr(setuptools, "setup", lambda **kwargs: setup_kwargs.update(kwargs))
    spec = importlib.util.spec_from_file_location("iac_code_setup_for_test", PROJECT_ROOT / "setup.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._TEST_SETUP_KWARGS = setup_kwargs
    return module


def _assert_expanded_selling_references(package_root: Path, skill_names: tuple[str, ...]) -> None:
    for skill_name in skill_names:
        references = package_root / "pipeline" / "selling" / "skills" / skill_name / "references"
        assert references.is_dir()
        assert not references.is_symlink()
        for name in ("ros-template.md", "terraform-template.md", "template-parameters.md"):
            assert not (references / name).exists() and not (references / name).is_symlink()
            assert (package_root / "knowledge/clouds/aliyun/products/ros" / name).is_file()
        assert not (references / "cloud-products").exists() and not (references / "cloud-products").is_symlink()
        assert (package_root / "knowledge/clouds/aliyun/products/ecs/ecs.md").is_file()
        assert (package_root / "knowledge/clouds/aliyun/products/ga/ga.md").is_file()
        assert not (references / "solutions").exists() and not (references / "solutions").is_symlink()
        assert not (references / "coupons.md").exists()
        assert (package_root / "knowledge/clouds/aliyun/solutions/iac-code-web.md").is_file()
        assert (package_root / "knowledge/clouds/aliyun/solutions/iac-code-web.ros.yml").is_file()
        recommendation = (references / "template-parameter-recommendation.md").read_text(encoding="utf-8")
        assert "ros_estimate_template_cost" in recommendation
        assert 'action="GetTemplateEstimateCost"' not in recommendation


def _seed_solution_first_skill_files(package_root: Path) -> None:
    """Model build_py copying package data before setup materializes references."""
    shutil.copytree(PROJECT_ROOT / "src/iac_code/knowledge", package_root / "knowledge")
    target_skills = package_root / "pipeline" / "selling_solution_first" / "skills"
    for skill_name in (
        "iac-aliyun-solution-first",
        "iac-aliyun-deploying",
        "iac-aliyun-materialize-selected-candidate",
    ):
        source = SOLUTION_FIRST_SKILLS / skill_name
        target = target_skills / skill_name
        target.mkdir(parents=True, exist_ok=True)
        for filename in ("SKILL.md", "evals.json"):
            source_file = source / filename
            if source_file.is_file():
                shutil.copy2(source_file, target / filename)


def _assert_expanded_solution_first_resources(package_root: Path, setup_module) -> None:
    skills = package_root / "pipeline" / "selling_solution_first" / "skills"
    deploying = skills / "iac-aliyun-deploying"
    materialize_references = skills / "iac-aliyun-materialize-selected-candidate" / "references"

    assert deploying.is_dir() and not deploying.is_symlink()
    assert (deploying / "SKILL.md").is_file()
    assert (deploying / "evals.json").is_file()
    assert (deploying / "SKILL.md").read_bytes() == (SOLUTION_FIRST_SKILLS / deploying.name / "SKILL.md").read_bytes()
    assert (deploying / "evals.json").read_bytes() == (
        SOLUTION_FIRST_SKILLS / deploying.name / "evals.json"
    ).read_bytes()
    assert materialize_references.is_dir() and not materialize_references.is_symlink()
    for name in ("ros-template.md", "terraform-template.md", "template-parameters.md"):
        alias = package_root / "skills/bundled/iac_aliyun/references" / name
        assert not alias.exists() and not alias.is_symlink()
    # Every copied Skill can follow product topics and cross-Wiki links after installation.
    assert not list(package_root.rglob("cloud-products"))
    for page in (package_root / "knowledge").rglob("*.md"):
        body = page.read_text(encoding="utf-8")
        assert "本产品知识已迁移" not in body
        for href in re.findall(r"\]\(([^)]+)\)", body):
            if not href.startswith(("http://", "https://", "#")):
                assert href.startswith("knowledge://"), (page, href)
                target = (package_root / "knowledge" / href[len("knowledge://") :]).resolve()
                assert target.is_file(), (page, href)
                assert target.is_relative_to(package_root.resolve()), (page, href)

    _assert_expanded_selling_references(
        package_root,
        setup_module.SELLING_IAC_ALIYUN_SKILLS,
    )
    for skill_name in setup_module.SELLING_SOLUTION_FIRST_REFERENCE_SKILLS:
        references = skills / skill_name / "references"
        assert references.is_dir() and not references.is_symlink()
        for name in ("ros-template.md", "terraform-template.md", "template-parameters.md"):
            assert not (references / name).exists() and not (references / name).is_symlink()
        assert not (references / "cloud-products").exists() and not (references / "cloud-products").is_symlink()
        assert not (references / "solutions").exists() and not (references / "solutions").is_symlink()
        assert not (references / "coupons.md").exists()
        assert (package_root / "knowledge/clouds/aliyun/products/swas/swas.md").read_bytes() == (
            PROJECT_ROOT / "src/iac_code/knowledge/clouds/aliyun/products/swas/swas.md"
        ).read_bytes()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("reference", "expected"),
    [
        ("knowledge://clouds/aliyun/products/swas/swas.md", ["OriginPrice", "包月价格"]),
        ("knowledge://clouds/aliyun/products/ecs/ecs.md", ["## 镜像选择", "## 安全组最佳实践"]),
        ("knowledge://clouds/aliyun/products/ecs/sizing.md", ["突发性能型", "CPU 积分"]),
        ("knowledge://clouds/aliyun/products/bss/coupons.md", ["DescribeCoupon", "DescribeCouponItemList"]),
        ("knowledge://clouds/aliyun/products/ecs/availability.md", ["CpuCoreCount", "MemorySize"]),
        ("knowledge://common/hardware/intel-arc-pro-b70.md", ["32 GB GDDR6", "Xe2"]),
        ("knowledge://clouds/aliyun/products/ros/ros-template.md", ["ALIYUN::ECS::RunCommand", "## Outputs"]),
        ("knowledge://clouds/aliyun/products/ros/template-parameters.md", ["AssociationProperty", "ParameterGroups"]),
        (
            "knowledge://clouds/aliyun/products/ros/terraform-template.md",
            ["knowledge://clouds/aliyun/products/ros/template-parameters.md"],
        ),
        (
            "knowledge://clouds/aliyun/solutions/iac-code-web.md",
            ["knowledge://clouds/aliyun/solutions/iac-code-web.ros.yml"],
        ),
        ("knowledge://clouds/aliyun/solutions/iac-code-web.ros.yml", ["acs:solution:iac-code:iac-code-web"]),
    ],
)
async def test_installed_step_one_can_read_guides_from_an_unrelated_workspace(
    tmp_path,
    monkeypatch,
    reference,
    expected,
):
    setup_module = _load_setup_module(monkeypatch)
    package_root = tmp_path / "installed" / "iac_code"
    _seed_solution_first_skill_files(package_root)
    setup_module._copy_selling_skill_references_to_package_root(package_root)
    monkeypatch.setattr(path_safety, "get_iac_code_application_root", lambda: package_root)
    skill_root = package_root / "pipeline/selling_solution_first/skills/iac-aliyun-solution-first"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    roots = [str(skill_root)]
    tool_input = {"path": reference if reference.startswith("knowledge://") else f"references/{reference}"}
    tool = ReadFileTool()

    permission = await tool.check_permissions(
        tool_input,
        ToolPermissionContext(cwd=str(workspace), trusted_read_directories=roots, relative_read_directories=roots),
    )
    assert permission.behavior == "allow"
    result = await tool.execute(
        tool_input=tool_input,
        context=ToolContext(cwd=str(workspace), trusted_read_directories=roots, relative_read_directories=roots),
    )
    assert not result.is_error
    assert all(value in result.content for value in expected)
    if reference == "knowledge://clouds/aliyun/products/ecs/ecs.md":
        links = re.findall(r"\]\((knowledge://clouds/aliyun/products/ros/[^)]+)\)", result.content)
        assert set(links) == {
            "knowledge://clouds/aliyun/products/ros/ros-template.md",
            "knowledge://clouds/aliyun/products/ros/terraform-template.md",
        }
        for href in links:
            assert (
                await tool.check_permissions(
                    {"path": href},
                    ToolPermissionContext(
                        cwd=str(workspace),
                    ),
                )
            ).behavior == "allow"
            linked = await tool.execute(
                tool_input={"path": href},
                context=ToolContext(
                    cwd=str(workspace),
                ),
            )
            assert not linked.is_error and "File:" in linked.content


def test_selling_skill_references_are_expanded_for_installed_artifacts(monkeypatch, tmp_path):
    setup_module = _load_setup_module(monkeypatch)
    build_lib = tmp_path / "build_lib"
    _seed_solution_first_skill_files(build_lib / "iac_code")

    setup_module._copy_selling_skill_references(str(build_lib))

    _assert_expanded_selling_references(build_lib / "iac_code", setup_module.SELLING_IAC_ALIYUN_SKILLS)
    _assert_expanded_solution_first_resources(build_lib / "iac_code", setup_module)


def test_selling_skill_references_are_expanded_for_sdist_release_tree(monkeypatch, tmp_path):
    setup_module = _load_setup_module(monkeypatch)
    release_tree = tmp_path / "iac_code-0.6.0"
    _seed_solution_first_skill_files(release_tree / "src" / "iac_code")

    setup_module._copy_selling_skill_references_to_sdist_release_tree(str(release_tree))

    _assert_expanded_selling_references(release_tree / "src" / "iac_code", setup_module.SELLING_IAC_ALIYUN_SKILLS)
    _assert_expanded_solution_first_resources(release_tree / "src" / "iac_code", setup_module)


def test_selling_skill_references_expand_windows_symlink_placeholder_files(monkeypatch, tmp_path):
    setup_module = _load_setup_module(monkeypatch)
    source_root = tmp_path / "src" / "iac_code"
    selling_refs = source_root / "pipeline" / "selling" / "references"
    selling_refs.mkdir(parents=True)
    (selling_refs / "template-parameter-recommendation.md").write_text(
        "pipeline ros_estimate_template_cost recommendation",
        encoding="utf-8",
    )
    monkeypatch.setattr(setup_module, "SELLING_REFERENCES_DIR", selling_refs)
    build_lib = tmp_path / "build_lib"
    _seed_solution_first_skill_files(build_lib / "iac_code")
    for group, names in (
        ("selling", setup_module.SELLING_IAC_ALIYUN_SKILLS),
        ("selling_solution_first", setup_module.SELLING_SOLUTION_FIRST_REFERENCE_SKILLS),
    ):
        for name in names:
            references = build_lib / "iac_code/pipeline" / group / "skills" / name / "references"
            references.parent.mkdir(parents=True, exist_ok=True)
            references.write_text(
                "../../references" if group == "selling" else "../../../selling/references", encoding="utf-8"
            )

    setup_module._copy_selling_skill_references(str(build_lib))

    package_root = build_lib / "iac_code"
    _assert_expanded_selling_references(package_root, setup_module.SELLING_IAC_ALIYUN_SKILLS)
    references = (
        package_root / "pipeline" / "selling" / "skills" / setup_module.SELLING_IAC_ALIYUN_SKILLS[0] / "references"
    )
    for name in ("ros-template.md", "terraform-template.md", "template-parameters.md"):
        alias = package_root / "skills/bundled/iac_aliyun/references" / name
        assert not alias.exists() and not alias.is_symlink()
        assert not (references / name).exists()
        assert (package_root / "knowledge/clouds/aliyun/products/ros" / name).is_file()
    assert not list(package_root.rglob("cloud-products"))
    solution_first = package_root / "pipeline" / "selling_solution_first" / "skills"
    assert (solution_first / "iac-aliyun-deploying" / "SKILL.md").read_bytes() == (
        SOLUTION_FIRST_SKILLS / "iac-aliyun-deploying" / "SKILL.md"
    ).read_bytes()
    assert not (solution_first / "iac-aliyun-deploying" / "references" / "solutions").exists()
    assert (
        solution_first
        / "iac-aliyun-materialize-selected-candidate"
        / "references"
        / "template-parameter-recommendation.md"
    ).read_text(encoding="utf-8") == "pipeline ros_estimate_template_cost recommendation"


def test_selling_pipeline_python_runtime_files_are_discovered_for_installed_artifacts():
    packages = set(setuptools.find_namespace_packages(where=str(PROJECT_ROOT / "src")))

    assert "iac_code.pipeline.selling.hooks" in packages
    assert "iac_code.pipeline.selling.tools" in packages


def test_legacy_setup_build_keeps_babel_install_fallback():
    setup_py = (PROJECT_ROOT / "setup.py").read_text(encoding="utf-8")

    assert 'pip", "install", "babel' in setup_py
    assert "ensurepip" in setup_py
    assert "apt-get" in setup_py
    assert "get-pip.py" in setup_py


def test_legacy_setup_declares_package_metadata(monkeypatch):
    setup_module = _load_setup_module(monkeypatch)
    kwargs = setup_module._TEST_SETUP_KWARGS

    assert kwargs["name"] == "iac_code"
    assert kwargs["version"] == iac_code.__version__
    assert kwargs["package_dir"] == {"": "src"}
    assert "iac_code.pipeline.selling.tools" in kwargs["packages"]
    assert "iac_code.pipeline.selling.hooks" in kwargs["packages"]
    assert kwargs["entry_points"] == {"console_scripts": ["iac-code=iac_code.cli.main:app"]}
    assert kwargs["install_requires"]
    assert "a2a" in kwargs["extras_require"]


def test_web_static_assets_are_included_in_package_data():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    package_data = data["tool"]["setuptools"]["package-data"]["iac_code"]

    assert "**/*.html" in package_data
    assert "**/*.css" in package_data
    assert "**/*.js" in package_data
    assert "**/*.json" in package_data
    assert "**/*.svg" in package_data
    assert "**/*.LICENSE" in package_data
    assert "**/*.NOTICE" in package_data
    _assert_eraser_vendor_assets_are_packaged(package_data)
    assert "**/*THIRD_PARTY_NOTICES" in package_data


def test_web_static_assets_are_included_in_legacy_setup_package_data(monkeypatch):
    setup_module = _load_setup_module(monkeypatch)
    kwargs = setup_module._TEST_SETUP_KWARGS

    for package_data in (setup_module.PACKAGE_DATA["iac_code"], kwargs["package_data"]["iac_code"]):
        assert "**/*.html" in package_data
        assert "**/*.css" in package_data
        assert "**/*.js" in package_data
        assert "**/*.json" in package_data
        assert "**/*.svg" in package_data
        assert "**/*.LICENSE" in package_data
        assert "**/*.NOTICE" in package_data
        _assert_eraser_vendor_assets_are_packaged(package_data)
        assert "**/*THIRD_PARTY_NOTICES" in package_data


def test_default_install_includes_http_and_pipeline_runtime_dependencies(monkeypatch):
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    setup_module = _load_setup_module(monkeypatch)

    for dependencies in (data["project"]["dependencies"], setup_module.INSTALL_REQUIRES):
        assert any(dependency.startswith("a2a-sdk[") for dependency in dependencies)
        assert any(dependency.startswith("starlette>=") for dependency in dependencies)
        assert any(dependency.startswith("uvicorn[standard]>=") for dependency in dependencies)
    assert data["project"]["optional-dependencies"]["http"] == []
    assert setup_module.EXTRAS_REQUIRE["http"] == []
