#!/usr/bin/env python3
"""Offline negative controls for the executable Step2 CDN CI acceptance checks."""

from __future__ import annotations

import argparse
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    args.run_dir = args.run_dir.resolve()
    args.run_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(Path(__file__).resolve().parents[4])
    junit = args.run_dir / "pytest.xml"
    code = pytest.main([
        "-q", "--tb=short", "-o", "addopts=", "tests/scripts/test_materialize_boundary.py",
        "tests/scripts/test_cdn_step2_review.py",
        "--basetemp=" + str(args.run_dir / "pytest"), "--junitxml=" + str(junit),
    ])
    try:
        cases = ET.parse(junit).findall(".//testcase")
        completed = len(cases) >= 10 and not any(
            case.find(tag) is not None for case in cases for tag in ("failure", "error", "skipped"))
    except (OSError, ET.ParseError):
        cases, completed = [], False
    passed = code == 0 and completed
    summary = {
        "scenario": "materialize-boundary-contract", "status": "passed" if passed else "failed",
        "checks": {"CDN Step2 acceptance and negative controls": passed}, "test_count": len(cases),
    }
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
