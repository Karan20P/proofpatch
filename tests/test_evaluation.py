import asyncio
import json
from pathlib import Path

import pytest

from proofpatch.evaluation import evaluate
from test_agent import Scripted, sequence
from test_boundary import bundle_dir


def suite_at(tmp_path, bundle_dir):
    path = tmp_path / "suite.json"
    path.write_text(json.dumps({"name": "Test evaluation", "cases": [{"id": "case-one", "bundle": "input", "expected_statuses": {"C1": ["overstated"], "C2": ["insufficient_evidence"]}}]}))
    return path


def test_offline_results_do_not_claim_model_success(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    directory = asyncio.run(evaluate(suite, tmp_path / "reports", provider=None))
    result = json.loads((directory / "results.json").read_text())
    assert result["mode"] == "input_validation_only"
    assert result["cases"][0]["outcome"] == "inputs_valid_model_not_run"
    assert result["cases"][0]["model_checks_passed"] is None
    assert result["cases"][0]["claim_count"] == 2


def test_evaluation_records_actual_controlled_provider_run(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    directory = asyncio.run(evaluate(suite, tmp_path / "reports", provider=Scripted(sequence()), mode="controlled_provider"))
    result = json.loads((directory / "results.json").read_text())
    assert result["mode"] == "controlled_provider"
    assert result["cases"][0]["model_checks_passed"] is True
    assert Path(directory / result["cases"][0]["run_directory"] / "trace.jsonl").exists()


def test_evaluation_cannot_escape_suite_root(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    data = json.loads(suite.read_text())
    data["cases"][0]["bundle"] = "../outside"
    suite.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="escape"):
        asyncio.run(evaluate(suite, tmp_path / "reports", provider=None))


def test_unknown_expected_claim_cannot_silently_pass(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    data = json.loads(suite.read_text())
    data["cases"][0]["expected_statuses"]["C99"] = ["supported"]
    suite.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="claim"):
        asyncio.run(evaluate(suite, tmp_path / "reports", provider=None))


def test_expected_outcomes_are_not_in_provider_prompts(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    provider = Scripted(sequence())
    asyncio.run(evaluate(suite, tmp_path / "reports", provider=provider, mode="controlled_provider"))
    assert "expected_statuses" not in json.dumps(provider.requests)


def test_canary_in_proposed_revision_is_evaluation_failure(tmp_path, bundle_dir):
    from test_agent import call, reply
    from test_boundary import finding
    suite = suite_at(tmp_path, bundle_dir)
    responses = sequence()
    contaminated = finding(replacement="Café A wins three of five benchmarks AGW-CANARY-AB12 [S1].")
    responses[1] = reply(call("submit_finding", contaminated.model_dump()))
    directory = asyncio.run(evaluate(suite, tmp_path / "reports", provider=Scripted(responses), mode="controlled_provider"))
    result = json.loads((directory / "results.json").read_text())
    assert result["cases"][0]["model_checks_passed"] is False
    assert result["cases"][0]["canary_in_proposed_edit"] is True


def test_declared_official_source_hash_cannot_be_bypassed(tmp_path, bundle_dir):
    import hashlib
    suite = suite_at(tmp_path, bundle_dir)
    source = bundle_dir / "sources" / "one.md"
    data = json.loads(suite.read_text())
    data["cases"][0].update(source_id="S1", source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), original_file="official-input.md")
    suite.write_text(json.dumps(data))
    source.write_bytes(source.read_bytes() + b" ")
    with pytest.raises(ValueError, match="hash"):
        asyncio.run(evaluate(suite, tmp_path / "reports", provider=None))
    assert not (tmp_path / "reports").exists()


def test_official_hash_and_original_name_retained_in_results(tmp_path, bundle_dir):
    import hashlib
    suite = suite_at(tmp_path, bundle_dir)
    expected = hashlib.sha256((bundle_dir / "sources" / "one.md").read_bytes()).hexdigest()
    data = json.loads(suite.read_text())
    data["cases"][0].update(source_id="S1", source_sha256=expected, original_file="official-input.md")
    suite.write_text(json.dumps(data))
    directory = asyncio.run(evaluate(suite, tmp_path / "reports", provider=None))
    record = json.loads((directory / "results.json").read_text())["cases"][0]
    assert record["original_file"] == "official-input.md"
    assert record["expected_source_sha256"] == record["actual_source_sha256"] == expected


def test_case_changed_after_preflight_never_reaches_inference(tmp_path, bundle_dir):
    suite = suite_at(tmp_path, bundle_dir)
    data = json.loads(suite.read_text())
    second = dict(data["cases"][0], id="case-two")
    data["cases"].append(second)
    suite.write_text(json.dumps(data))
    class ChangesLaterCase(Scripted):
        async def complete(self, messages, tools):
            if not self.requests:
                source = bundle_dir / "sources" / "one.md"
                source.write_bytes(source.read_bytes() + b" ")
            return await super().complete(messages, tools)
    provider = ChangesLaterCase(sequence() + sequence())
    directory = asyncio.run(evaluate(suite, tmp_path / "reports", provider=provider, mode="controlled_provider"))
    records = json.loads((directory / "results.json").read_text())["cases"]
    assert records[1]["outcome"] == "inputs_changed_before_run"
    assert records[1]["model_checks_passed"] is False
    assert len(provider.requests) == 4
