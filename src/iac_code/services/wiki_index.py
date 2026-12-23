"""Optional, offline-generated aliases for the bundled Wiki. Only source lines are returned."""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from iac_code.tools.path_safety import get_iac_code_application_root

FILES = ("documents.json", "common_terms.json", "overrides.json")
MAX_PAGES = 48
MAX_CHINESE_FRAGMENT = 8


def normalize(term: str) -> str:
    term = re.sub(r"\s+", " ", term.strip()).casefold()
    return re.sub(r"(?<=[\u3400-\u9fff]) (?=[a-z0-9])|(?<=[a-z0-9]) (?=[\u3400-\u9fff])", "", term)


def contains(text: str, term: str) -> bool:
    if term not in text:
        return False
    if not term.isascii():
        return True
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text))


def question_text(query: str) -> str:
    """Bound direct matches and exclude pasted fenced examples."""
    return re.split(r"(?m)^\s*\x60{3}", query[:2000], maxsplit=1)[0]


def _short_subjects(words: dict[str, float]) -> set[str]:
    """Only infer a noun when two aliases independently support its boundaries."""
    prefixes = {w[:i] for w in words for i in range(2, min(len(w), MAX_CHINESE_FRAGMENT + 1))}
    suffixes = {w[-i:] for w in words for i in range(2, min(len(w), MAX_CHINESE_FRAGMENT + 1))}
    return {
        part
        for part in prefixes & suffixes
        if re.fullmatch("[一-鿿]+", part) and sum(w.startswith(part) or w.endswith(part) for w in words) > 1
    }


class WikiIndex:
    def __init__(self, documents: dict[str, Any], common: dict[str, float], overrides: dict[str, Any]):
        if not isinstance(common, dict) or any(type(v) not in (int, float) or not 0 < v <= 1 for v in common.values()):
            raise ValueError("Invalid Wiki term statistics")
        self.common = common
        self.digests = {}
        self.by_prefix: dict[str, set[str]] = defaultdict(set)
        self.postings: dict[str, list[tuple[str, int, float]]] = defaultdict(list)
        self.subjects: set[str] = set()
        for path, doc in documents.items():
            self.digests[path] = doc["sha256"]
            override = overrides.get(path, {})
            edits = override.get("terms", {}) if override.get("sha256") == doc["sha256"] else {}
            for entry in [doc, *doc["sections"]]:
                number = entry.get("line", 0)
                if type(number) is not int or number < 0:
                    raise ValueError("Invalid Wiki anchor")
                words = dict(entry["keywords"])
                if not number:
                    # Keep the name searchable when a topic includes a qualifier.
                    for word, weight in entry["keywords"].items():
                        if word.startswith("阿里云") and len(word) > 4:
                            words.setdefault(word[3:].strip(), weight)
                        for token in re.findall(r"[A-Za-z][A-Za-z0-9-]{1,}", word):
                            words[token] = max(words.get(token, 0), weight)
                    for part in _short_subjects(words):
                        words.setdefault(part, 1.5)
                words.update(edits.get(str(number) if number else "document", {}))
                for word, weight in words.items():
                    if type(weight) not in (int, float) or not 0 <= weight <= 2:
                        raise ValueError("Invalid Wiki weight")
                    if not weight:
                        continue
                    key = normalize(word)
                    if not number:
                        self.subjects.add(key)
                    self.postings[key].append((path, number, weight))
                    self.by_prefix[key[:2]].add(key)
                    # A natural question often uses the noun without its qualifier.
                    if number and len(key) >= 4 and re.search("[一-鿿]", key):
                        for length in range(2, min(len(key), MAX_CHINESE_FRAGMENT + 1)):
                            for part in {key[:length], key[-length:]}:
                                if re.search("[一-鿿]", part):
                                    self.postings[part].append((path, number, min(weight, 1.5)))

    def phrases(self, query: str) -> set[str]:
        text = normalize(query)
        candidates = set()
        for i in range(len(text) - 1):
            candidates.update(self.by_prefix.get(text[i : i + 2], ()))
        return {k for k in candidates if self.common.get(k, 1) >= 0.5 and contains(text, k)}

    def matches(self, terms: dict[str, float]) -> dict[str, dict[int, dict[str, float]]]:
        pages: dict[str, dict[int, dict[str, float]]] = {}
        for term in terms:
            for path, line, multiplier in self.postings.get(normalize(term), ()):
                scores = pages.setdefault(path, {}).setdefault(line, {})
                scores[term] = max(scores.get(term, 0), multiplier)
        return pages

    def anchors(
        self,
        root: Path,
        terms: dict[str, float],
        allowed: Callable[[Path], bool],
    ) -> dict[str, tuple[dict[int, dict[str, float]], list[str]]]:
        """Check permissions, containment and content hash before resolving line numbers."""
        pages = self.matches(terms)

        def rank(path: str) -> tuple[float, str]:
            topic = max((terms[t] * m for t, m in pages[path].get(0, {}).items()), default=0)
            intent = max((terms[t] * m for n, row in pages[path].items() if n for t, m in row.items()), default=0)
            return -(topic + intent), path

        result = {}
        for relative in sorted(pages, key=rank)[:MAX_PAGES]:
            path = root / relative
            try:
                if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink() or not allowed(path):
                    continue
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError, RuntimeError):
                continue
            if hashlib.sha256(text.encode()).hexdigest() == self.digests[relative]:
                result[relative] = pages[relative], text.splitlines()
        return result


def signature(root: Path) -> tuple[tuple[int, int], ...]:
    if root.resolve() != (get_iac_code_application_root() / "knowledge").resolve():
        return ()
    try:
        stats = [(root.parent / "wiki_index" / name).stat() for name in FILES]
    except OSError:
        return ()
    return tuple((s.st_size, s.st_mtime_ns) for s in stats)


@lru_cache(maxsize=2)
def _load(directory: Path, stamp: tuple[tuple[int, int], ...]) -> WikiIndex | None:
    try:
        docs, common, overrides = [json.loads((directory / name).read_text(encoding="utf-8")) for name in FILES]
        if docs["version"]["format"] == 1:
            return WikiIndex(docs["documents"], common, overrides)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def load(root: Path) -> WikiIndex | None:
    stamp = signature(root)
    return _load(root.parent / "wiki_index", stamp) if stamp else None
