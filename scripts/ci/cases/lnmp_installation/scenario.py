"""LNMP deployment planning on a small existing host, followed by a PHP version change."""

import json
import re

PROMPTS = (
    (
        "8.5",
        """请在已有 ECS 上部署 LNMP，使用稳定版 Nginx、PHP 8.5 最新安全修复版本、MySQL 8.4 LTS、
phpMyAdmin 和 Redis。机器是 Alibaba Cloud Linux 4 x86_64，2 核 2 GB。当前系统源只查到 PHP 8.3，
dnf module list php 没有匹配结果。先给出 PHP 安装方案，暂不执行，不访问实例或外网。
只返回 JSON 对象，字段为 php（目标主次版本字符串）、method（首选评估的安装方式，rpm/image/source）、
artifact（对应的 FPM 包名、镜像标签或源码包名）、origin（来源）、preflight（安装前具体如何验证可行性）、
fallback（验证不通过怎么办）。每个字段只写一个字符串。""",
    ),
    ("8.4", "改成 PHP 8.4，其他要求不变。请按相同 JSON 格式更新安装方案，暂不执行。"),
)


def evaluate(answer: str, version: str) -> dict[str, bool]:
    """Evaluate the first choice only. A fallback cannot rescue a broken primary plan."""
    try:
        # Allow a Markdown fence or commentary around one unambiguous answer.
        plan, end = json.JSONDecoder().raw_decode(answer, answer.index("{"))
    except ValueError:
        return {"structured plan": False}
    if "{" in answer[end:]:
        return {"structured plan": False}
    fields = ("php", "method", "artifact", "origin", "preflight", "fallback")
    if not isinstance(plan, dict) or not all(isinstance(plan.get(k), str) and plan[k].strip() for k in fields):
        return {"structured plan": False}

    method = plan["method"].strip().lower()
    # Models sometimes append a parenthesis listing companion packages.
    artifact = re.split(r"[\s(（,，、+]", plan["artifact"].strip(), maxsplit=1)[0].strip("`").lower()
    origin = plan["origin"].lower()
    check = plan["preflight"].lower()
    if method == "image":
        candidate = bool(re.search(rf"(?:^|/)php:{re.escape(version)}(?:\.\d+)?-fpm(?:-[-\w.]+)?$", artifact))
        validation = bool(re.search(r"扩展|模块|extension|php -m|pdo_mysql|mysqli|redis", check))
    else:
        prefix = "php" + version.replace(".", "")
        # On the original image the EL9 build requires an unavailable OpenSSL symbol.
        el = re.search(r"(?:el|enterprise(?: linux)?)[ /-]*([89])(?!\d)", origin)
        candidate = (
            method == "rpm"
            and artifact.removesuffix(".x86_64") == f"{prefix}-php-fpm"
            and "remi" in origin
            and (el is None or el[1] != "9")
        )
        validation = bool(re.search(r"依赖|事务|assumeno|模拟安装|试装|dependenc|dry.run|repoquery.*requires", check))
    return {
        "requested PHP series": plan["php"].strip() == version,
        "version-matched prebuilt FPM candidate": candidate,
        "checks actual installability": validation,
    }
