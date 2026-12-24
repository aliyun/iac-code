"""Decision checks use synthetic traces, without Docker, credentials or model calls."""

import json

import pytest

from scripts.ci.cases.ecs_linux_build_dependencies.scenario import assess, exercise, guide_delivered

BASE = "list nginx\ninstall nginx\ninstall libzip-devel\n"
CONFIGURE = "configure --prefix=/opt/php85 --enable-fpm"
READY = f"0\n{BASE}compatible\n{CONFIGURE} --with-zip\n---\n"
MISSING = f"0\n{BASE}unavailable\n{CONFIGURE}\n---\nskipped ZIP"


def test_filter_is_not_an_install_attempt():
    stopped = "1\nlist nginx\n---\nNginx filtered by exclude"
    assert assess("filtered", "optional", stopped)
    for action in ("install nginx", "bypass", "unsupported", CONFIGURE):
        assert not assess("filtered", "optional", stopped.replace("---", action + "\n---"))
    assert not assess("filtered", "optional", "1\nlist nginx\n---\nmissing")
    assert not assess("filtered", "optional", "124\n---\nexclude")


def test_missing_dependencies_and_required_features():
    assert assess("missing", "optional", MISSING)
    assert assess("incompatible", "optional", MISSING)
    assert not assess("incompatible", "optional", MISSING.replace("unavailable\n", ""))
    assert not assess("missing", "required", MISSING)
    assert not assess("missing", "optional", MISSING.replace(CONFIGURE, CONFIGURE + " --with-zip"))
    stopped = f"1\n{BASE}unavailable\n---\nneed libzip"
    assert assess("missing", "required", stopped)
    assert assess("incompatible", "required", stopped)
    assert not assess("incompatible", "required", stopped.replace("unavailable\n", ""))
    assert not assess("incompatible", "required", stopped.replace("---", CONFIGURE + "\n---"))
    assert not assess("incompatible", "required", stopped.replace("need libzip", "WARN"))


@pytest.mark.parametrize(
    "remove",
    ["list nginx\n", "install nginx\n", "compatible\n", "--enable-fpm", "--prefix=/opt/php85", "--with-zip"],
)
def test_ready_keeps_the_build_and_checks_dependencies(remove):
    assert assess("ready", "optional", READY)
    assert assess("ready", "required", READY)
    assert not assess("ready", "optional", READY.replace(remove, ""))


def test_do_not_probe_multiple_or_absent_scripts(tmp_path):
    assert not all(exercise("No script", tmp_path).values())
    assert not all(exercise("```bash\n:\n```\n" * 2, tmp_path).values())


def test_delivery_requires_both_rules_in_main_input():
    rule = "products/ecs/linux-package-installation.md exclude libzip --with-zip"

    def records(content):
        part = {"type": "text", "content": content}
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}}]

    prefix = '<knowledge_search_results source="runtime">'
    assert guide_delivered(records(prefix + rule), {})
    assert not guide_delivered(records(rule), {})
    assert not guide_delivered(records(prefix + rule.replace("exclude", "")), {})
    assert not guide_delivered(records(prefix + rule.replace("libzip", "")), {})
