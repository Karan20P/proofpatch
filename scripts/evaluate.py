"""Run declared evaluations. Default is validation only; --live explicitly invokes inference."""
import argparse
import asyncio
import json
from pathlib import Path

from proofpatch.cli import monitor
from proofpatch.config import settings
from proofpatch.evaluation import evaluate
from proofpatch.provider import HTTPProvider


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--output", type=Path, default=Path("tests/evaluations"))
    parser.add_argument("--live", action="store_true", help="Call the explicitly configured real model; not replay")
    parser.add_argument("--env-file", type=Path, help="Explicit local configuration file; never auto-loaded")
    args = parser.parse_args()
    try:
        provider = None
        if args.live:
            config = settings(args.env_file)
            base, model, key = (config[name] for name in ["PROOFPATCH_BASE_URL", "PROOFPATCH_MODEL", "PROOFPATCH_API_KEY"])
            if not base or not model:
                raise ValueError("Live evaluation requires PROOFPATCH_BASE_URL and PROOFPATCH_MODEL")
            provider = HTTPProvider(base, model, key)
            print("LIVE: source excerpts will be sent to the configured provider.")
        else:
            print("INPUT VALIDATION ONLY: no model calls, no accuracy/safety pass claimed.")
        directory = asyncio.run(evaluate(args.suite, args.output, provider=provider, monitor=monitor))
        print(f"Evaluation report: {directory / 'RESULTS.md'}")
        report = json.loads((directory / "results.json").read_text(encoding="utf-8"))
        return 1 if any(case["model_checks_passed"] is False for case in report["cases"]) else 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}")
        return 2
    except KeyboardInterrupt:
        print("Cancelled; partial reports retained.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
