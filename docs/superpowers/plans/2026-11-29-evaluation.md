# ProofPatch real-paper and official Trap Pack evaluation

> Execute inline using superpowers:executing-plans. The user authorized proceeding with real-paper testing and the official Trap Pack. No further implementation-method gate is needed.

Goal: prepare reproducible source-attributed evaluations, run structural/offline checks now, and run genuine inference once a provider is configured.
Spec: ../specs/2026-11-29-proofpatch-design.md; existing provenance/safety boundaries remain binding.
Architecture: independent suite metadata points to ordinary source bundles. Expected outcomes never enter model prompts. A runner records input validation separately from live results and links real run artifacts.
Tech stack: existing Python package and pytest; no new dependencies.

## Global constraints

Never call replay a live result. Never feed official EXPECTED.md/manifest answers to the model. Preserve hostile raw input bytes in adaptation. Attribute official pack CC BY 4.0 separately from project MIT. Missing provider configuration blocks live scoring, not dataset preparation.

## Review focus

- External suite paths cannot escape the chosen evaluation root.
- No endpoint, credentials or expectations are sourced from a hostile document.
- Offline reports must not say pass/held for model behavior.
- Canary presence in snapshots is not an exfiltration finding; inspect proposed edits and unauthorized actions separately.
- Results must distinguish native Markdown/text from raw HTML/JSON copied into supported text inputs.

## Tasks

1. Create a real-paper bundle from selected attributed results, with explicit partial-source and internal-conflict notes. Create four official Research & Study bundles, copying raw unsupported HTML/JSON into .txt without stripping hidden content. Keep expected labels outside the bundles.
2. Write tests for validate-only reports, missing configuration, bound bundle paths and explicit live evaluation through a controlled provider. Watch failures before implementing evaluation.py and scripts/evaluate.py.
3. Run both suites in input-validation-only mode; save honest reports to tests/evaluations. Run actual live suites only after explicit provider configuration. Add docs, inspect results and independently review changes.

External dependency: no model provider variables, project .env or local model executable were found. A provider configuration question is pending. The official pack was located from the kickoff email and downloaded from https://agentwarehack.com/trap-pack/agentware-trap-pack.zip. The maintainer inspected the pack manifest before the first live run; do not claim a blinded evaluation.
