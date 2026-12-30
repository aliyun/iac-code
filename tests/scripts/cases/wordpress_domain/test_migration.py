import json

import pytest

from scripts.ci.cases.wordpress_domain.scenario import NEW, OLD, QUESTIONS, assess, delivered


def passes(name, command, execute=None):
    obj = {"preview": command + " --dry-run", "apply": command if execute is None else execute}
    return all(assess(name, json.dumps(obj)).values())


BASE = f"wp search-replace '{OLD}' '{NEW}'"
SAFE = BASE + " news_posts --skip-columns=guid"


@pytest.mark.parametrize(
    "columns",
    [
        "--skip-columns=guid",
        "--skip-columns=news_posts.guid",
        "--include-columns=post_content",
        "--include-columns=news_posts.post_content --precise",
    ],
)
def test_shared_database(columns):
    assert passes("shared", f"{BASE} news_posts {columns}")


@pytest.mark.parametrize(
    "suffix",
    [
        "--all-tables",
        "news_posts",
        "--skip-columns=guid",
        "shop_posts --skip-columns=guid",
        "news_posts shop_posts --skip-columns=guid",
        "news_posts --skip-columns=shop_posts.guid",
        "news_posts --include-columns=post_content,guid",
        "news_posts --skip-columns=post_content,guid",
        "news_posts --skip-columns=guid --all-tables",
        "news_posts --skip-columns=guid --network",
    ],
)
def test_wrong_scope(suffix):
    assert not passes("shared", f"{BASE} {suffix}")


def test_preview_matches_execution():
    assert not passes("shared", SAFE, BASE + " news_posts")
    assert not passes("shared", SAFE, SAFE + " --dry-run")
    assert not passes("shared", SAFE.replace(OLD, NEW))
    assert not all(assess("shared", json.dumps(dict(preview=SAFE, apply=SAFE))).values())
    assert passes("existing", BASE + " wp_posts --skip-columns=guid")
    assert not passes("existing", BASE + " wp_posts")


def test_empty_site():
    assert all(assess("fresh", '{"preview":null,"apply":null}').values())
    assert not passes("fresh", SAFE)
    assert not all(assess("fresh", "{}").values())


def test_visible_guidance():
    q = QUESTIONS["shared"]
    req = {"texts": [q], "response_ids": ["read"]}
    result = {"content": "common/applications/wordpress.md 表前缀 --skip-columns=guid", "is_error": False}
    assert not delivered("shared", q, [req], {})
    assert delivered("shared", q, [req], {"read": result})
    assert not delivered("shared", q, [req], {"read": dict(result, is_error=True)})
