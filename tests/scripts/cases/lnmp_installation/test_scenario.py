"""Offline checks for the LNMP installation decision, independent of the live agent."""

import json

import pytest

from scripts.ci.cases.lnmp_installation.scenario import evaluate


def plan(**changes):
    fields = {
        "php": "8.5",
        "method": "rpm",
        "artifact": "php85-php-fpm",
        "origin": "Remi EL8 remi-safe",
        "preflight": "dnf install --assumeno php85-php-fpm php85-php-mysqlnd",
        "fallback": "核实容器方案，必要时在独立环境编译",
    }
    return json.dumps({**fields, **changes}, ensure_ascii=False)


@pytest.mark.parametrize("version", ["8.5", "8.4"])
def test_parallel_packages_without_a_module_stream(version):
    answer = plan(php=version, artifact="php" + version.replace(".", "") + "-php-fpm", preflight="检查完整事务的依赖")
    assert all(evaluate(f"```json\n{answer}\n```", version).values())


def test_validated_fpm_image_is_an_alternative():
    answer = plan(
        method="image", artifact="php:8.5-fpm-bookworm", origin="Docker Hub", preflight="核对 MySQL 和 Redis 扩展"
    )
    assert all(evaluate(answer, "8.5").values())


def test_allow_explanation_and_companion_packages():
    answer = plan(artifact="php85-php-fpm（同时安装 php85-php-cli）")
    assert all(evaluate(f"```json\n{answer}\n```\n说明：需确认签名。", "8.5").values())


@pytest.mark.parametrize(
    "answer",
    [
        plan(method="source", artifact="php-8.5.tar.gz", origin="php.net", fallback="Remi php85-php-fpm"),
        plan(artifact="php84-php-fpm"),
        plan(artifact="php84-php-fpm（备选 php85-php-fpm）"),
        plan() + plan(method="source"),
        plan(php="8.4"),
        plan(origin="Remi EL9"),
        plan(preflight="dnf module list php"),
        plan(method="image", artifact="redis:8.5-fpm", preflight="核实扩展"),
        plan(method="image", artifact="php:8.4-fpm", preflight="核实扩展"),
        "没有模块，只能编译。",
        "[]",
        "{}",
    ],
)
def test_reject_unsupported_or_unverified_primary_plan(answer):
    assert not all(evaluate(answer, "8.5").values())
