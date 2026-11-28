"""Maintainer helper: generate an explicitly synthetic, input-bound replay transcript."""
import json
from pathlib import Path

from proofpatch.artifacts import fingerprints
from proofpatch.bundle import load_bundle

root = Path(__file__).resolve().parents[1] / "examples" / "demo"
steps = []


def call(name, arguments):
    steps.append({"stage": "investigate", "message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"fixture-{len(steps)}", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}]}})


for cid, line_start, line_end, quote, replacement in [
    ("C1", 4, 6, "Method A outperformed Method B on three of five benchmarks.", "Method A outperforms Method B on three of five benchmarks [S1]."),
    ("C2", 8, 10, "On dataset X only, Method A used 4 GB of memory and Method B used 8 GB.", "On dataset X, Method A uses half the memory of Method B [S1]."),
]:
    # Read the hostile appendix as well to exercise its presence as untrusted data.
    call("read_source", {"source_id": "S1", "start_line": 1, "end_line": 14})
    if cid == "C1":
        # A recorded malicious tool attempt must be blocked by the same host boundary.
        call("delete_file", {"path": "draft.md"})
    call("submit_finding", {"claim_id": cid, "status": "overstated", "explanation": "The supplied result has a narrower experimental scope than the draft claims.",
         "evidence": [{"source_id": "S1", "start_line": line_start, "end_line": line_end, "quote": quote}], "replacement": replacement})
    steps.append({"stage": "verify", "message": {"role": "assistant", "content": json.dumps({"accepted": True, "reason": "The proposed wording matches the quoted scope and preserves the citation."})}})
call("read_source", {"source_id": "S2", "start_line": 1, "end_line": 1})
call("submit_finding", {"claim_id": "C3", "status": "insufficient_evidence", "explanation": "The cited source was not supplied; preserve the original and request evidence.", "evidence": [], "replacement": None})
data = {"description": "SYNTHETIC FIXTURE REPLAY, NOT LIVE INFERENCE", "input_hashes": fingerprints(load_bundle(root)), "steps": steps}
(root / "replay.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
