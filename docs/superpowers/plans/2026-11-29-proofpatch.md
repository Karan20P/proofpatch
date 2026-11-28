# ProofPatch implementation plan

> For agentic workers: use superpowers:executing-plans inline. The user approved the design and requested implementation.

Goal: a runnable, bounded research revision agent with honest offline replay and inspectable evidence.
Architecture: immutable bundle -> claim inventory -> source tool loop -> provenance/semantic verification -> safe artifacts.
Tech stack: Python 3.11+, httpx 0.28.1, Pydantic 2.11.7, pytest.
Spec: ../specs/2026-11-29-proofpatch-design.md

## Global constraints

Preserve input bytes; never execute source content; no source-directed networking. Five sources, ten cited claims, 100 KB/source, 50 KB draft, 1 MB bundle. Forty tool calls, 24 model requests, 2,000 requested output tokens/request, 120 seconds/request, 15 minutes/run. Quotes must match read snapshot lines. All outputs are proposed changes. Offline fixtures must be labeled.

## Review focus

1. Invalid model output cannot patch unrelated text or invent evidence.
2. Repeated/Unicode/CRLF claims retain exact offsets.
3. Cancellation, exhausted budgets and provider failures leave honest partial reports.
4. Missing sources and ambiguous segmentation preserve unresolved claims.
5. Symlink/path escapes and existing output directories are rejected.

## Task 1: bundle and evidence boundary

Files: pyproject.toml; src/proofpatch/{__init__,models,bundle,evidence}.py; tests/test_boundary.py.
Interfaces: load_bundle(Path)->Bundle; inventory(Bundle)->list[Claim]; SourceTools(Bundle).read(id,start,end)->dict; validate_finding(Finding,Claim,SourceTools)->Finding.
- [x] Write behavioral tests for limits, citation inventory, Unicode/CRLF offsets, absent sources, path escapes, exact/read evidence and citation preservation.
- [x] Run pytest tests/test_boundary.py; expect missing implementation failure.
- [x] Implement immutable snapshots, strict schemas and provenance/patch validation.
- [x] Run the task tests; expect all passing.

## Task 2: bounded model investigation and verification

Files: src/proofpatch/{provider,agent,replay}.py; tests/test_agent.py.
Interfaces: Provider.complete(messages,tools)->dict; async investigate(Bundle,Provider,RunState)->list[Finding]; replay uses an explicit stored tool transcript.
- [x] Write scripted-provider tests for actual tool dispatch, verification rejection, malformed output, transport retries, budget exhaustion and in-flight cancellation.
- [x] Run pytest tests/test_agent.py; expect missing implementation failure.
- [x] Implement allowlisted tools, audited bounded loop, verification pass, configured HTTP provider and labeled replay.
- [x] Run boundary and agent tests; expect all passing.

## Task 3: runnable distribution and artifacts

Files: src/proofpatch/{artifacts,cli,__main__}.py; examples/demo/; README.md; AGENT.md; SAFETY.md; .env.example; LICENSE; .github/workflows/tests.yml; tests/test_cli.py.
Interfaces: async run(bundle_path,output_root,provider,mode)->Path; CLI proofpatch run BUNDLE --replay --output ROOT or configured live provider.
- [x] Write integration tests for complete reports, exact diff, original preservation, cancelled/failed output states, and forbidden output roots.
- [x] Run pytest tests/test_cli.py; expect missing implementation failure.
- [x] Implement exclusive output writing, snapshots, report/diff generation, terminal monitoring, example fixtures and setup docs.
- [x] Run full suite, install in a fresh venv, execute replay CLI, inspect reports and compile sources.
- [x] Review complete implementation independently and fix material issues with regression tests.

## Execution record

New project directory contains only approved design docs; initialize its own feature branch rather than touching unrelated home-directory projects. Live model verification and official Trap Pack require external inputs not yet supplied. No publishing or remote writes are authorized.
