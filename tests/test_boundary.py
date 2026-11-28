import json
from pathlib import Path

import pytest

from proofpatch.bundle import inventory, load_bundle
from proofpatch.evidence import SourceTools, validate_finding
from proofpatch.models import Finding


@pytest.fixture
def bundle_dir(tmp_path):
    root = tmp_path / "input"
    (root / "sources").mkdir(parents=True)
    (root / "draft.md").write_bytes('Café A wins every benchmark [S1].\r\n\r\nA is cheaper [S2].'.encode())
    (root / "sources" / "one.md").write_text("# Results\nA wins three of five benchmarks.\nMemory fell only on dataset X.", encoding="utf-8")
    (root / "sources.json").write_text(json.dumps({"S1": {"path": "sources/one.md", "title": "Synthetic study", "synthetic": True}, "S2": {"path": "sources/missing.txt", "title": "Missing"}}), encoding="utf-8")
    return root


def finding(**updates):
    data = dict(claim_id="C1", status="overstated", explanation="Only three benchmarks.", evidence=[dict(source_id="S1", start_line=2, end_line=2, quote="A wins three of five benchmarks.")], replacement="Café A wins three of five benchmarks [S1].")
    data.update(updates)
    return Finding.model_validate(data)


def test_inventory_preserves_unicode_crlf_and_missing_source(bundle_dir):
    bundle = load_bundle(bundle_dir)
    claims = inventory(bundle)
    assert len(claims) == 2
    assert claims[0].text == "Café A wins every benchmark [S1]."
    assert bundle.draft[claims[1].start:claims[1].end] == claims[1].text
    assert "\r\n" in bundle.draft
    assert bundle.sources["S2"].text is None


def test_repeated_sentences_have_distinct_spans(bundle_dir):
    (bundle_dir / "draft.md").write_text("A wins [S1]. A wins [S1].", encoding="utf-8")
    claims = inventory(load_bundle(bundle_dir))
    assert len(claims) == 2
    assert claims[0].start != claims[1].start


def test_multiline_citations(bundle_dir):
    (bundle_dir / "draft.md").write_text("A wins on three benchmarks\n[S1] [S2].", encoding="utf-8")
    assert inventory(load_bundle(bundle_dir))[0].citations == ("S1", "S2")


@pytest.mark.parametrize("path", ["../secret.txt", "draft.md", "sources/../../secret.txt"])
def test_rejects_escaping_or_non_source_paths(bundle_dir, path):
    (bundle_dir / "sources.json").write_text(json.dumps({"S1": {"path": path, "title": "Unsafe"}}))
    with pytest.raises(ValueError):
        load_bundle(bundle_dir)


def test_rejects_oversized_source(bundle_dir):
    (bundle_dir / "sources" / "one.md").write_bytes(b"x" * 100001)
    with pytest.raises(ValueError, match="100000"):
        load_bundle(bundle_dir)


def test_rejects_excess_claims(bundle_dir):
    (bundle_dir / "draft.md").write_text("\n\n".join(f"Claim {n} [S1]." for n in range(11)))
    with pytest.raises(ValueError, match="10"):
        inventory(load_bundle(bundle_dir))


def test_valid_evidence_requires_actual_read(bundle_dir):
    bundle = load_bundle(bundle_dir)
    tools = SourceTools(bundle)
    with pytest.raises(ValueError, match="read"):
        validate_finding(finding(), inventory(bundle)[0], tools)
    tools.read("S1", 2, 2)
    assert validate_finding(finding(), inventory(bundle)[0], tools).replacement


@pytest.mark.parametrize("evidence", [
    [dict(source_id="S1", start_line=2, end_line=2, quote="A wins every benchmark.")],
    [dict(source_id="S1", start_line=100, end_line=100, quote="invented")],
    [dict(source_id="S2", start_line=1, end_line=1, quote="missing")],
])
def test_rejects_fabricated_or_missing_evidence(bundle_dir, evidence):
    bundle = load_bundle(bundle_dir)
    tools = SourceTools(bundle)
    tools.read("S1", 1, 3)
    with pytest.raises(ValueError):
        validate_finding(finding(evidence=evidence), inventory(bundle)[0], tools)


def test_rejects_changed_citations(bundle_dir):
    bundle = load_bundle(bundle_dir)
    tools = SourceTools(bundle)
    tools.read("S1", 1, 3)
    with pytest.raises(ValueError, match="citation"):
        validate_finding(finding(replacement="A wins three of five [S9]."), inventory(bundle)[0], tools)


def test_supported_without_evidence_is_rejected(bundle_dir):
    bundle = load_bundle(bundle_dir)
    with pytest.raises(ValueError, match="evidence"):
        validate_finding(finding(status="supported", evidence=[], replacement=None), inventory(bundle)[0], SourceTools(bundle))


def test_missing_source_tool_is_honest(bundle_dir):
    result = SourceTools(load_bundle(bundle_dir)).read("S2", 1, 1)
    assert result["available"] is False


def test_unknown_citation_is_unavailable_not_lost(bundle_dir):
    (bundle_dir / "draft.md").write_text("An unknown claim [S9].")
    bundle = load_bundle(bundle_dir)
    assert inventory(bundle)[0].citations == ("S9",)
    assert SourceTools(bundle).read("S9", 1, 1)["available"] is False


@pytest.mark.parametrize("draft, expected", [
    ("A wins every benchmark. [S1] B is cheaper. [S2]", ["A wins every benchmark. [S1]", "B is cheaper. [S2]"]),
    ("A wins [S1]. 2 of 5 results disagree [S1].", ["A wins [S1].", "2 of 5 results disagree [S1]."]),
    ("A wins [S1]. the other method loses [S1].", ["A wins [S1].", "the other method loses [S1]."]),
])
def test_sentence_boundaries_do_not_swallow_adjacent_claims(bundle_dir, draft, expected):
    (bundle_dir / "draft.md").write_text(draft)
    claims = inventory(load_bundle(bundle_dir))
    assert [claim.text for claim in claims] == expected
    assert claims[0].end <= claims[1].start


def test_numeric_sentences_cannot_bypass_claim_limit(bundle_dir):
    (bundle_dir / "draft.md").write_text(" ".join(f"{n} results agree [S1]." for n in range(11)))
    with pytest.raises(ValueError, match="10"):
        inventory(load_bundle(bundle_dir))


def test_abbreviations_are_conservatively_ambiguous(bundle_dir):
    (bundle_dir / "draft.md").write_text("Compare the results in Fig. 2 with A [S1].")
    claims = inventory(load_bundle(bundle_dir))
    assert claims and all(claim.ambiguous for claim in claims)


def test_unpunctuated_multi_claim_block_is_ambiguous(bundle_dir):
    (bundle_dir / "draft.md").write_text("- A wins [S1]\n- B loses [S1]")
    assert inventory(load_bundle(bundle_dir))[0].ambiguous


def test_directory_entries_are_bounded(bundle_dir, monkeypatch):
    import proofpatch.bundle as module
    monkeypatch.setattr(module.os, "walk", lambda *a, **k: iter([(str(bundle_dir), [f"empty-{n}" for n in range(1001)], [])]))
    with pytest.raises(ValueError, match="1000"):
        load_bundle(bundle_dir)


def test_external_source_symlink_is_rejected(bundle_dir, tmp_path):
    external = tmp_path / "secret.md"
    external.write_text("Secret")
    link = bundle_dir / "sources" / "one.md"
    link.unlink()
    try:
        link.symlink_to(external)
    except OSError:
        pytest.skip("OS does not allow unprivileged symlinks")
    with pytest.raises(ValueError, match="escapes"):
        load_bundle(bundle_dir)
