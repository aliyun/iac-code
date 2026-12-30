"""Keep the scheduled Wiki inventory in sync with the shipped pages and CI registry."""

import json
from pathlib import Path
from urllib.parse import urlsplit

from scripts.ci.local_cases import load_case_specs


def test_scheduled_wiki_inventory():
    repo = Path(__file__).resolve().parents[2]
    root = repo / "src/iac_code/knowledge"
    cases = {spec["name"]: spec for spec in load_case_specs(repo)}
    inventory = json.loads((repo / "scripts/wiki-updates.json").read_text(encoding="utf-8"))
    assert inventory["version"] == 1
    pages = inventory["documents"]
    assert len({page["path"] for page in pages}) == len(pages)
    for page in pages:
        path = (root / page["path"]).resolve()
        assert path.is_relative_to(root.resolve()) and path.suffix == ".md"
        body = path.read_text(encoding="utf-8")
        assert page["title"].strip() and body.strip()
        assert type(page["interval_days"]) is int and 1 <= page["interval_days"] <= 365
        assert page["cases"] and len(page["cases"]) == len(set(page["cases"]))
        for name in page["cases"]:
            case = cases[name]
            assert (case["suite"], case["group"]) == ("live", "readonly")
            folder = Path(case["script"]).parent.name
            assert any((repo / "tests/scripts/cases" / folder).glob("test_*.py"))
        assert 1 <= len(page["sources"]) <= 10
        for source in page["sources"]:
            url = urlsplit(source["url"])
            assert url.scheme == "https" and url.hostname and url.username is None and url.password is None
            assert url.port in (None, 443)
            assert any(url.hostname == h or url.hostname.endswith("." + h) for h in ("aliyun.com", "alibabacloud.com"))
            assert source["focus"].strip() and source["url"] in body
