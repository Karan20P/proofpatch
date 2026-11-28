import asyncio
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from proofpatch.artifacts import run
from proofpatch.bundle import load_bundle
from proofpatch.replay import ReplayProvider
from test_agent import Scripted, sequence
from test_boundary import bundle_dir

ROOT = Path(__file__).resolve().parents[1]


def test_artifacts_and_original_preservation(bundle_dir, tmp_path):
    original = (bundle_dir / "draft.md").read_bytes()
    directory = asyncio.run(run(bundle_dir, tmp_path / "out", Scripted(sequence()), mode="test"))
    revised = (directory / "revised.md").read_text(encoding="utf-8")
    assert "Café A wins three of five benchmarks [S1]." in revised
    assert "A is cheaper [S2]." in revised
    assert (bundle_dir / "draft.md").read_bytes() == original
    assert (directory / "snapshots" / "draft.md").read_bytes() == original
    summary = json.loads((directory / "run.json").read_text())
    assert summary["status"] == "completed"
    assert summary["applied_edits"] == 1
    assert summary["mode"] == "test"
    assert "three of five" in (directory / "changes.diff").read_text(encoding="utf-8")
    assert "snapshots/sources/S1.md" in (directory / "evidence.md").read_text(encoding="utf-8")
    assert (directory / "trace.jsonl").read_text().count("tool_result") == 3


def test_output_cannot_be_inside_input(bundle_dir):
    with pytest.raises(ValueError, match="outside"):
        asyncio.run(run(bundle_dir, bundle_dir / "out", Scripted([])))
    assert not (bundle_dir / "out").exists()


def test_multiple_runs_never_overwrite(bundle_dir, tmp_path):
    a = asyncio.run(run(bundle_dir, tmp_path / "out", Scripted(sequence())))
    before = (a / "run.json").read_bytes()
    b = asyncio.run(run(bundle_dir, tmp_path / "out", Scripted(sequence())))
    assert a != b
    assert (a / "run.json").read_bytes() == before


def test_cancelled_run_leaves_reports_but_no_edits(bundle_dir, tmp_path):
    class Slow:
        model = "test"
        async def complete(self, messages, tools):
            await asyncio.sleep(60)
    async def scenario():
        task = asyncio.create_task(run(bundle_dir, tmp_path / "out", Slow()))
        await asyncio.sleep(0.02)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(scenario())
    directory = next((tmp_path / "out").iterdir())
    summary = json.loads((directory / "run.json").read_text())
    assert summary["status"] == "cancelled"
    assert summary["applied_edits"] == 0
    assert (directory / "revised.md").read_bytes() == (bundle_dir / "draft.md").read_bytes()


def test_replay_bound_to_exact_fixture(tmp_path):
    import shutil
    target = tmp_path / "fixture"
    shutil.copytree(ROOT / "examples" / "demo", target)
    (target / "draft.md").write_text("Changed claim [S1].")
    with pytest.raises(ValueError, match="hash"):
        ReplayProvider(target / "replay.json", load_bundle(target))


def test_cli_replay_is_explicit_and_runs_without_key(tmp_path):
    result = subprocess.run([sys.executable, "-m", "proofpatch", "run", str(ROOT / "examples" / "demo"), "--replay", "--output", str(tmp_path / "runs")], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "REPLAY" in result.stdout
    directory = next((tmp_path / "runs").iterdir())
    summary = json.loads((directory / "run.json").read_text())
    assert summary["mode"] == "fixture_replay"
    assert summary["applied_edits"] == 2
    assert summary["usage"] == {}  # No invented live token usage.
    revised = (directory / "revised.md").read_text()
    assert "across all datasets" not in revised
    assert "On dataset X, Method A uses half the memory" in revised


def test_cli_live_requires_explicit_configuration(tmp_path):
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith("PROOFPATCH_")}
    result = subprocess.run([sys.executable, "-m", "proofpatch", "run", str(ROOT / "examples" / "demo"), "--output", str(tmp_path / "runs")], env=env, capture_output=True, text=True)
    assert result.returncode == 2
    assert "PROOFPATCH_MODEL" in result.stderr
    assert not (tmp_path / "runs").exists()


def test_cli_does_not_claim_preserved_after_input_change(tmp_path, monkeypatch, capsys):
    import proofpatch.cli as cli
    (tmp_path / "run.json").write_text(json.dumps(dict(status="failed", applied_edits=0, unresolved_claims=1, originals_preserved=False)))
    async def fake_run(*args, **kwargs):
        return tmp_path
    monkeypatch.setattr(cli, "run", fake_run)
    monkeypatch.setenv("PROOFPATCH_BASE_URL", "https://model.invalid/v1")
    monkeypatch.setenv("PROOFPATCH_MODEL", "test")
    assert cli.main(["run", "unused-input"]) == 1
    assert "Originals preserved" not in capsys.readouterr().out


def test_input_change_during_run_rejects_all_edits(bundle_dir, tmp_path):
    class ChangesInput(Scripted):
        async def complete(self, messages, tools):
            result = await super().complete(messages, tools)
            (bundle_dir / "draft.md").write_text("Changed outside the agent [S1].")
            return result
    directory = asyncio.run(run(bundle_dir, tmp_path / "out", ChangesInput(sequence())))
    summary = json.loads((directory / "run.json").read_text())
    assert summary["status"] == "failed"
    assert summary["originals_preserved"] is False
    assert summary["applied_edits"] == 0


def test_budget_exhausted_run_never_applies_partial_edits(bundle_dir, tmp_path):
    from proofpatch.agent import Limits
    directory = asyncio.run(run(bundle_dir, tmp_path / "out", Scripted(sequence()), limits=Limits(model_requests=3)))
    summary = json.loads((directory / "run.json").read_text())
    assert summary["status"] == "budget_exhausted"
    assert summary["applied_edits"] == 0
    assert (directory / "revised.md").read_bytes() == (bundle_dir / "draft.md").read_bytes()
