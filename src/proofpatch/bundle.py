import os
import re
from pathlib import Path

from pydantic import TypeAdapter

from .models import Bundle, Claim, Source, SourceEntry

CITATION = re.compile(r"\[(S[1-9][0-9]*)\]")


def confined(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes allowed directory: {path.name}")
    return resolved


def _read(path: Path, root: Path, limit: int) -> bytes:
    target = confined(path, root)
    with target.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"{path.name} exceeds {limit} bytes")
    return raw


def load_bundle(root: Path) -> Bundle:
    root = root.resolve(strict=True)
    total = count = 0
    for directory, dirs, files in os.walk(root, followlinks=False):
        count += len(dirs) + len(files)
        if count > 1000:
            raise ValueError("Bundle exceeds 1000 directory entries")
        for name in dirs + files:
            confined(Path(directory) / name, root)
        for name in files:
            total += (Path(directory) / name).stat().st_size
            if count > 1000 or total > 1_000_000:
                raise ValueError("Bundle exceeds 1000 files or 1000000 bytes")
    draft_bytes = _read(root / "draft.md", root, 50_000)
    manifest_bytes = _read(root / "sources.json", root, 50_000)
    entries = TypeAdapter(dict[str, SourceEntry]).validate_json(manifest_bytes)
    if len(entries) > 5:
        raise ValueError("At most 5 sources are supported")
    sources = {}
    for key, entry in entries.items():
        if not CITATION.fullmatch(f"[{key}]"):
            raise ValueError("Source IDs must use S1, S2, ...")
        relative = Path(entry.path)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "sources":
            raise ValueError(f"Invalid source path for {key}")
        path = confined(root / relative, root / "sources")
        if path.suffix.lower() not in {".md", ".txt"}:
            raise ValueError("Only Markdown/text sources are supported")
        raw = _read(path, root / "sources", 100_000) if path.exists() else None
        sources[key] = Source(key, entry, raw.decode("utf-8") if raw is not None else None, raw)
    return Bundle(root, draft_bytes.decode("utf-8"), draft_bytes, manifest_bytes, sources)


def inventory(bundle: Bundle) -> list[Claim]:
    claims = []
    # Retain post-punctuation citations with their sentence. Do not assume the
    # next sentence starts with an uppercase letter. Preserve every input offset.
    delimiter = re.compile(r"(?<=[.!?])(?:[ \t\r\n]*\[S[1-9][0-9]*\])*[ \t\r\n]+(?=[^\s\[])")
    abbreviation = re.compile(r"\b(?:e\.g|i\.e|et al|Fig|Eq|Dr|Prof|vs|etc)\.", re.IGNORECASE)
    blocks = []
    paragraph_start = 0
    for separator in list(re.finditer(r"\r?\n[ \t]*\r?\n", bundle.draft)) + [None]:
        end = separator.start() if separator else len(bundle.draft)
        paragraph = bundle.draft[paragraph_start:end]
        if abbreviation.search(paragraph):
            # We cannot safely determine sentence boundaries in these paragraphs.
            blocks.append((paragraph_start, end, True))
        else:
            boundaries = [paragraph_start] + [paragraph_start + m.end() for m in delimiter.finditer(paragraph)] + [end]
            blocks.extend((a, b, False) for a, b in zip(boundaries, boundaries[1:]))
        if separator:
            paragraph_start = separator.end()
    for begin, stop, uncertain in blocks:
        segment = bundle.draft[begin:stop]
        left = len(segment) - len(segment.lstrip())
        text = segment.strip()
        citations = tuple(dict.fromkeys(CITATION.findall(text)))
        if not citations:
            continue
        # Refuse to patch paragraph-sized or structurally ambiguous Markdown blocks.
        cited_lines = sum(bool(CITATION.search(line)) for line in text.splitlines())
        if cited_lines > 10:
            raise ValueError("At most 10 cited claim sentences are supported")
        ambiguous = uncertain or cited_lines > 1 or len(text) > 1000 or bool(re.search(r"(?m)^\s*(?:#|```|\|)", text))
        claims.append(Claim(f"C{len(claims) + 1}", text, begin + left, begin + left + len(text), citations, ambiguous))
    if len(claims) > 10:
        raise ValueError("At most 10 cited claim sentences are supported")
    return claims
