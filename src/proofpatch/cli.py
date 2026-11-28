import argparse
import asyncio
import json
import sys
from pathlib import Path

from .artifacts import run
from .bundle import load_bundle
from .config import settings
from .provider import HTTPProvider
from .replay import ReplayProvider


def monitor(event: dict):
    kind = event["event"]
    if kind == "artifacts_created":
        print(f"Artifacts: {event['directory']}", flush=True)
    elif kind == "claim_started":
        print(f"[{event['claim_id']}] Investigating cited sources", flush=True)
    elif kind == "tool_call":
        print(f"  Tool: {event['name']}", flush=True)
    elif kind == "tool_blocked":
        print("  BLOCKED: invalid or unauthorized tool action", flush=True)
    elif kind == "model_request":
        print(f"  Model request {event['number']}/24 ({event['stage']})", flush=True)
    elif kind == "claim_finished":
        print(f"  Result: {event['status']}; independently verified={event['verified']}", flush=True)
    elif kind == "run_stopped":
        print(f"STOP: {event['reason']}", flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="ProofPatch: evidence-backed proposed research revisions")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("run", help="Investigate a local draft and supplied sources")
    command.add_argument("bundle", type=Path)
    command.add_argument("--output", type=Path, default=Path("runs"))
    command.add_argument("--replay", action="store_true", help="Explicit offline fixture transcript replay, not live inference")
    command.add_argument("--env-file", type=Path, help="Explicit local provider configuration file (not auto-loaded)")
    args = parser.parse_args(argv)
    try:
        if args.replay:
            bundle = load_bundle(args.bundle)
            provider = ReplayProvider(bundle.root / "replay.json", bundle)
            mode = "fixture_replay"
            print("FIXTURE REPLAY: no live model, no network, synthetic demonstration inputs.")
        else:
            config = settings(args.env_file)
            base = config["PROOFPATCH_BASE_URL"]
            model = config["PROOFPATCH_MODEL"]
            key = config["PROOFPATCH_API_KEY"]
            if not base or not model:
                raise ValueError("Set PROOFPATCH_BASE_URL and PROOFPATCH_MODEL; set PROOFPATCH_API_KEY if required by your endpoint")
            provider = HTTPProvider(base, model, key)
            mode = "live"
            print("LIVE MODEL RUN: draft/source excerpts are sent to your configured provider. Ctrl+C stops the run.")
        directory = asyncio.run(run(args.bundle, args.output, provider, mode=mode, monitor=monitor))
        summary = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        print(f"Status: {summary['status']}; {summary['applied_edits']} proposed edits; {summary['unresolved_claims']} unresolved claims")
        print(f"Read: {directory / 'evidence.md'}")
        if summary["originals_preserved"]:
            print("Originals preserved. Review proposed changes before using them.")
        else:
            print("Input changed during the run; no proposed edits were applied. Inspect the saved snapshots.")
        return 0 if summary["status"] == "completed" else 1
    except KeyboardInterrupt:
        print("Cancelled. Partial reports are in the printed artifacts directory; no proposed edits applied.", file=sys.stderr)
        return 130
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
