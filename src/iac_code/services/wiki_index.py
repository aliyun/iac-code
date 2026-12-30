"""Optional, offline-generated aliases for the bundled Wiki. Only source lines are returned."""

from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
import zlib
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any

FILES = ("documents.json", "common_terms.json", "overrides.json")
BUNDLE = "search-*.zip"
BUNDLE_VERSION = 2
Posting = tuple[str, int, float]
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
        self.corpus: _Corpus | None = None
        self.common = common
        self.digests = {}
        # Keep inferred aliases searchable, but remember which postings came
        # directly from Wiki metadata. A phrase can have both kinds of hits.
        self.by_prefix: dict[str, dict[str, list[int]]] = defaultdict(dict)
        postings: dict[str, list[Posting]] = defaultdict(list)
        self.postings: Mapping[str, list[Posting]] = postings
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
                overrides_for_entry = edits.get(str(number) if number else "document", {})
                words.update(overrides_for_entry)
                for word, weight in words.items():
                    if type(weight) not in (int, float) or not 0 <= weight <= 2:
                        raise ValueError("Invalid Wiki weight")
                    if not weight:
                        continue
                    key = normalize(word)
                    if not number:
                        self.subjects.add(key)
                    positions = self.by_prefix[key[:2]].setdefault(key, [])
                    if word in entry["keywords"] or word in overrides_for_entry:
                        positions.append(len(postings[key]))
                    postings[key].append((path, number, weight))
                    # A natural question often uses the noun without its qualifier.
                    if number and len(key) >= 4 and re.search("[一-鿿]", key):
                        for length in range(2, min(len(key), MAX_CHINESE_FRAGMENT + 1)):
                            for part in {key[:length], key[-length:]}:
                                if re.search("[一-鿿]", part):
                                    postings[part].append((path, number, min(weight, 1.5)))

    def phrases(self, query: str, *, explicit_only: bool = False) -> set[str]:
        text = normalize(query)
        candidates = set()
        for i in range(len(text) - 1):
            candidates.update(self.by_prefix.get(text[i : i + 2], ()))
        return {
            k
            for k in candidates
            if self.common.get(k, 1) >= 0.5 and (not explicit_only or self.by_prefix[k[:2]][k]) and contains(text, k)
        }

    def matches(
        self, terms: dict[str, float], *, explicit_only: bool = False
    ) -> dict[str, dict[int, dict[str, float]]]:
        pages: dict[str, dict[int, dict[str, float]]] = {}
        for term in terms:
            key = normalize(term)
            rows = self.postings.get(key, ())
            if explicit_only:
                rows = [rows[i] for i in self.by_prefix.get(key[:2], {}).get(key, ())]
            for path, line, multiplier in rows:
                scores = pages.setdefault(path, {}).setdefault(line, {})
                scores[term] = max(scores.get(term, 0), multiplier)
        return pages

    def anchors(
        self,
        root: Path,
        terms: dict[str, float],
        allowed: Callable[[Path], bool],
    ) -> dict[str, tuple[dict[int, dict[str, float]], list[str]]]:
        """Resolve candidates. Packaged hits are checked against disk after ranking."""
        pages = self.matches(terms)

        def rank(path: str) -> tuple[float, str]:
            topic = max((terms[t] * m for t, m in pages[path].get(0, {}).items()), default=0)
            intent = max((terms[t] * m for n, row in pages[path].items() if n for t, m in row.items()), default=0)
            return -(topic + intent), path

        result = {}
        base = root.resolve()
        for relative in sorted(pages, key=rank)[:MAX_PAGES]:
            if self.corpus is not None:
                if allowed(base / relative):
                    result[relative] = pages[relative], self.corpus.lines[relative]
                continue
            text = self.verified_text(base, relative, allowed)
            if text is not None:
                result[relative] = pages[relative], text.splitlines()
        return result

    def verified_text(self, base: Path, relative: str, allowed: Callable[[Path], bool]) -> str | None:
        path = base / relative
        try:
            if not path.resolve().is_relative_to(base) or path.is_symlink() or not allowed(path):
                return None
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError, RuntimeError):
            return None
        return text if hashlib.sha256(text.encode()).hexdigest() == self.digests.get(relative) else None


def _bucket(term: str) -> str:
    # Distribute frequent prefixes across small blocks. Python's hash() varies by process.
    return str(zlib.crc32(term.encode()) % 1024)


def _from_json(directory: Path) -> WikiIndex:
    docs, common, overrides = [json.loads((directory / name).read_text(encoding="utf-8")) for name in FILES]
    if docs["version"]["format"] != 1:
        raise ValueError("Unsupported Wiki index")
    return WikiIndex(docs["documents"], common, overrides)


def build_bundle(package: Path, *, originals: dict[str, str] | None = None) -> Path:
    """Compile in the staging tree, never in a mutable checkout. Uses only the standard library."""
    directory = package / "wiki_index"
    root = package / "knowledge"
    index = _from_json(directory)
    sources = {}
    texts = []
    for path in sorted(root.rglob("*.md")):
        if path.is_symlink():
            raise ValueError(f"Unexpected Wiki symlink: {path}")
        key = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        # Frozen runtimes substitute executable names without moving source lines.
        original = (originals or {}).get(key, text)
        if original.count("\n") != text.count("\n"):
            raise ValueError(f"Wiki lines moved during staging: {key}")
        if hashlib.sha256(original.encode()).hexdigest() != index.digests.get(key):
            raise ValueError(f"Stale Wiki metadata for {key}. Run scripts/generate_wiki_index.py --check")
        sources[key] = hashlib.sha256(text.encode()).hexdigest()
        texts.append(text)
    if sources.keys() != index.digests.keys():
        raise ValueError("Wiki page list differs from metadata")
    index.digests = sources
    pages = {path: i for i, path in enumerate(index.digests)}
    blocks: dict[str, dict[str, Any]] = defaultdict(dict)
    for term, entries in index.postings.items():
        blocks[_bucket(term)][term] = [(pages[path], line, weight) for path, line, weight in entries]

    def write(name: str, data: Any) -> None:
        raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        archive.writestr(zipfile.ZipInfo(name), raw, compress_type=zipfile.ZIP_DEFLATED)

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        write(
            "meta",
            {
                "version": BUNDLE_VERSION,
                "pages": list(index.digests.items()),
                "common": index.common,
                "subjects": sorted(index.subjects),
                "prefixes": index.by_prefix,
                "count": len(index.postings),
            },
        )
        write("corpus", texts)
        for key in sorted(blocks):
            write(key, blocks[key])

    data = output.getvalue()
    target = directory / f"search-{hashlib.sha256(data).hexdigest()}.zip"
    target.write_bytes(data)
    for old in directory.glob(BUNDLE):
        if old != target:
            old.unlink()
    return target


class _Corpus:
    """Candidate snapshot only. Check selected pages against the installed files before use."""

    def __init__(self, archive: zipfile.ZipFile, paths: list[str]) -> None:
        self.archive = archive
        self.paths = paths

    @cached_property
    def lines(self) -> dict[str, list[str]]:
        texts = json.loads(self.archive.read("corpus"))
        return {path: text.splitlines() for path, text in zip(self.paths, texts, strict=True)}

    def scan(self, pattern: str, limit: int) -> list[tuple[str, int, str]]:
        match = re.compile(pattern, re.IGNORECASE).search
        rows = []
        for path, lines in self.lines.items():
            for number, line in enumerate(lines, 1):
                if match(line):
                    rows.append((path, number, line))
                    if len(rows) == limit:
                        return rows
        return rows


class _Postings(Mapping[str, list[Posting]]):
    """Decode only the buckets queried. The archive is held in memory, with no open file handle."""

    def __init__(self, archive: zipfile.ZipFile, paths: list[str], count: int) -> None:
        self.archive = archive
        self.paths = paths
        self.count = count
        self.block = lru_cache(maxsize=32)(self._read)

    def _read(self, key: str) -> dict[str, list[tuple[int, int, float]]]:
        return json.loads(self.archive.read(key))

    def __getitem__(self, term: str) -> list[Posting]:
        return [(self.paths[i], line, weight) for i, line, weight in self.block(_bucket(term))[term]]

    def __len__(self) -> int:
        return self.count

    def __iter__(self) -> Iterator[str]:
        for name in self.archive.namelist():
            if name.isdigit():
                yield from self.block(name)


def _bundled(root: Path) -> bool:
    from iac_code.tools.path_safety import get_iac_code_application_root

    return root.resolve() == (get_iac_code_application_root() / "knowledge").resolve()


def signature(root: Path) -> tuple[tuple[int, int], ...]:
    if not _bundled(root):
        return ()
    try:
        directory = root.resolve().parent / "wiki_index"
        stats = [(directory / name).stat() for name in FILES]
    except OSError:
        return ()
    return tuple((s.st_size, s.st_mtime_ns) for s in stats)


class _IndexSnapshot:
    """Only warmup or a full lookup may build the index for a new file version."""

    def __init__(self, path: Path):
        self.path = path
        self.loaded = False
        self.index: WikiIndex | None = None

    def get(self, warm_only: bool) -> WikiIndex | None:
        if not self.loaded and not warm_only:
            self.index = _read_bundle(self.path) if self.path.suffix == ".zip" else _load(self.path)
            self.loaded = True
        return self.index


@lru_cache(maxsize=2)
def _snapshot(path: Path, stamp: tuple[tuple[int, int], ...]) -> _IndexSnapshot:
    return _IndexSnapshot(path)


def _load(directory: Path) -> WikiIndex | None:
    try:
        return _from_json(directory)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _read_bundle(path: Path) -> WikiIndex | None:
    try:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != path.stem.removeprefix("search-"):
            return None
        archive = zipfile.ZipFile(io.BytesIO(data))
        meta = json.loads(archive.read("meta"))
        if meta["version"] != BUNDLE_VERSION:
            return None
        index = WikiIndex({}, meta["common"], {})
        index.digests = dict(meta["pages"])
        index.subjects = set(meta["subjects"])
        index.by_prefix = meta["prefixes"]
        paths = list(index.digests)
        index.postings = _Postings(archive, paths, meta["count"])
        index.corpus = _Corpus(archive, paths)
        return index
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, zlib.error):
        return None


def bundle_path(root: Path) -> Path | None:
    # Only builds have an immutable bundle. The filename is the offline corpus fingerprint.
    if not _bundled(root):
        return None
    files = list((root.resolve().parent / "wiki_index").glob(BUNDLE))
    return files[0] if len(files) == 1 and not files[0].is_symlink() else None


def packaged_index(root: Path, *, warm_only: bool = False) -> WikiIndex | None:
    path = bundle_path(root)
    if path is None:
        return None
    try:
        stat = path.stat()
        return _snapshot(path, ((stat.st_size, stat.st_mtime_ns),)).get(warm_only)
    except OSError:
        return None


def load(root: Path, *, warm_only: bool = False) -> WikiIndex | None:
    index = packaged_index(root, warm_only=warm_only)
    if index is not None:
        return index
    stamp = signature(root)
    directory = root.resolve().parent / "wiki_index"
    return _snapshot(directory, stamp).get(warm_only) if stamp else None
