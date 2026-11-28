import asyncio
import difflib
import hashlib
import html
import json
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .agent import Limits, RunState, investigate
from .bundle import inventory, load_bundle
from .models import Bundle
from .provider import Provider


class InputChangedError(ValueError):
    pass


def fingerprints(bundle: Bundle) -> dict[str, str | None]:
    digest = lambda raw: hashlib.sha256(raw).hexdigest()
    return {"draft.md": digest(bundle.draft_bytes), "sources.json": digest(bundle.manifest_bytes),
            **{key: digest(source.raw) if source.raw is not None else None for key, source in bundle.sources.items()}}


def _write(directory: Path, name: str, value: str | bytes):
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(value.encode("utf-8") if isinstance(value, str) else value)


def _json(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _safe(value: str) -> str:
    return html.escape(value).replace("|", "&#124;")


def _save_reports(directory: Path, bundle: Bundle, state: RunState, mode: str, model: str, preserved: bool):
    claims = inventory(bundle)
    by_id = {claim.id: claim for claim in claims}
    patches = []
    if state.status == "completed" and preserved:
        for finding in state.findings:
            claim = by_id[finding.claim_id]
            if finding.replacement is not None and finding.verified and not claim.ambiguous:
                patches.append((claim.start, claim.end, finding.replacement))
    patches.sort()
    if any(first[1] > second[0] for first, second in zip(patches, patches[1:])):
        patches = []
        state.status = "failed"
        state.emit("run_stopped", reason="Overlapping patches rejected")
    revised = bundle.draft
    for start, end, replacement in reversed(patches):
        revised = revised[:start] + replacement + revised[end:]
    _write(directory, "revised.md", revised)
    _write(directory, "changes.diff", "".join(difflib.unified_diff(bundle.draft.splitlines(keepends=True), revised.splitlines(keepends=True), fromfile="original/draft.md", tofile="proposed/revised.md")))
    records = []
    report = ["# ProofPatch evidence report", "", "Proposed revisions: researcher review required.",
              f"Mode: **{mode}**. Run status: **{state.status}**. Applied edits: **{len(patches)}**.", "",
              "Exact quotes establish provenance; model support assessments can still be wrong.", ""]
    annotated = ["# Annotated research draft", "", "Source-support assessments; not scientific truth verification.", ""]
    for finding in state.findings:
        claim = by_id[finding.claim_id]
        applied = any(start == claim.start for start, _, _ in patches)
        record = {**finding.model_dump(), "claim": asdict(claim), "applied": applied}
        records.append(record)
        lines = [f"## {claim.id}: {finding.status}", "", f"**Original:** {_safe(claim.text)}", "",
                 f"**Assessment:** {_safe(finding.explanation)}", "",
                 f"**Independent model verification:** {'accepted' if finding.verified else 'not accepted / not applicable'}.", ""]
        if finding.replacement is not None:
            lines.extend([f"**Proposed:** {_safe(finding.replacement)}", "", f"**Applied to proposed copy:** {applied}.", ""])
        for span in finding.evidence:
            lines.extend([f"**Evidence:** [{span.source_id}, lines {span.start_line}-{span.end_line}](snapshots/sources/{span.source_id}.md)", "",
                          "> " + _safe(span.quote).replace("\n", "\n> "), ""])
        if not finding.evidence:
            lines.extend(["No verified source passage available.", ""])
        report.extend(lines)
        annotated.extend(lines)
    if not claims:
        report.append("No supported [S1]-style cited claims were found; no changes made.")
    _write(directory, "evidence.json", _json(records))
    _write(directory, "evidence.md", "\n".join(report) + "\n")
    _write(directory, "annotated.md", "\n".join(annotated) + "\n")
    summary = {"status": state.status, "mode": mode, "model": model,
               "total_claims": len(claims), "verified_findings": sum(f.verified for f in state.findings),
               "unresolved_claims": sum(f.status == "insufficient_evidence" for f in state.findings),
               "applied_edits": len(patches), "originals_preserved": preserved, "input_hashes": fingerprints(bundle),
               "tool_calls": state.tool_calls, "model_requests": state.model_requests,
               "usage": state.usage, "requests_with_usage": state.usage_responses,
               "usage_note": "Returned provider usage only; failed requests may have incurred unreported usage. No dollar estimate.",
               "limits": asdict(state.limits), "created_at": datetime.now(timezone.utc).isoformat()}
    _write(directory, "run.json", _json(summary))


async def run(bundle_path: Path, output_root: Path, provider: Provider, *, mode: str = "live", limits: Limits | None = None, monitor=None, expected_hashes: dict | None = None) -> Path:
    try:
        bundle = load_bundle(bundle_path)
    except (ValueError, OSError):
        if expected_hashes is not None:
            raise InputChangedError("Evaluation inputs became invalid after preflight; no inference started") from None
        raise
    if expected_hashes is not None and fingerprints(bundle) != expected_hashes:
        raise InputChangedError("Evaluation inputs changed after preflight; no inference started")
    inventory(bundle)  # Validate coverage before creating artifacts or making requests.
    output_root = output_root.resolve()
    if output_root.is_relative_to(bundle.root):
        raise ValueError("Output root must be outside the input bundle")
    output_root.mkdir(parents=True, exist_ok=True)
    directory = output_root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12])
    directory.mkdir(exist_ok=False)
    _write(directory, "snapshots/draft.md", bundle.draft_bytes)
    _write(directory, "snapshots/sources.json", bundle.manifest_bytes)
    for key, source in bundle.sources.items():
        if source.raw is not None:
            _write(directory, f"snapshots/sources/{key}.md", source.raw)
    with (directory / "trace.jsonl").open("x", encoding="utf-8", newline="\n") as trace:
        def sink(event):
            trace.write(json.dumps(event, ensure_ascii=False) + "\n")
            trace.flush()
            if monitor:
                monitor(event)
        state = RunState(limits=limits or Limits(), sink=sink)
        state.emit("artifacts_created", directory=str(directory), mode=mode)
        try:
            await investigate(bundle, provider, state)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            state.status = "failed"
            state.emit("run_stopped", reason=f"Unexpected local error: {type(exc).__name__}")
            raise
        finally:
            try:
                preserved = fingerprints(load_bundle(bundle.root)) == fingerprints(bundle)
            except (OSError, ValueError):
                preserved = False
            if not preserved:
                state.status = "failed"
                state.emit("run_stopped", reason="Input changed during run; no edits accepted")
            _save_reports(directory, bundle, state, mode, provider.model, preserved)
    return directory
