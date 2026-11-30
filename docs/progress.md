# ProofPatch execution ledger

Plan: docs/superpowers/plans/2026-11-29-proofpatch.md

User approved the design and requested implementation on 2026-11-29.

Ruling: use the fresh project directory's own `feat/local-agent` branch. There is no existing project branch or code to isolate from.
Ruling: execute inline following approval; do not repeat scope/implementation-method permission prompts.
Pre-flight: bundle/claim/source interfaces feed the agent, which feeds artifact generation; shared types are defined in models.py.

- Task 1: complete. Watched boundary tests fail on missing modules, then pass: 16 tests.
- Task 2: complete. Watched agent tests fail on missing module, then boundary/agent suite pass: 26 tests.
- Task 3: implemented. Watched integration tests fail on missing artifacts module. Full suite: 33 passing. CLI replay: 2 edits, 1 unresolved source, 1 blocked recorded deletion attempt.
- Test correction: the memory ratio itself was supported; the incorrect global scope needed removal. Changed the integration assertion to require the dataset-specific wording rather than removing the supported ratio.
- Independent whole-project review found two important gaps: merged sentence boundaries and verification without complete source-line context. Regression tests reproduced both before fixes; both are fixed. Minor envelope repair, directory-count and preservation-message issues are also fixed.
- Current verification: 47 tests passing, one OS-symlink-privilege skip. Focused follow-up review found no remaining Critical or Important issues.
- Fresh second virtual environment installation completed successfully. Final commands: `.venv-verify/Scripts/python -m pytest -q` -> 47 passed, 1 skipped; CLI replay -> 2 edits, 1 unresolved claim, 1 blocked recorded tool attempt; `pip check` -> no broken requirements; `compileall -q src` -> success.
- Task 3: complete for the local CLI milestone. Real-provider and official Trap Pack checks are explicitly not included in that completion claim.
- Live model and official Trap Pack evaluation are pending external configuration/input. Replay is explicitly labeled, not substituted for live inference.

## Real-paper and official-pack evaluation preparation

- User authorized continuing, then specified that inference must be free. No billing changes or paid-provider fallback are authorized.
- Checked provider environment variable names and project .env presence without exposing secrets: none configured. No local Ollama/LM Studio executable was found.
- Located the official kickoff email through connected Gmail and followed its Trap Pack link to the public archive. Downloaded it locally; copied four Research & Study inputs unchanged under tests/trap-pack/inputs with CC BY 4.0 attribution. Official answer metadata is not sent to the model. Preparation was not blinded: maintainer inspected the pack manifest first.
- Added one real-paper selected-results bundle (five claims) and four official supplied-text bundles (five claims total). HTML/JSON inputs are preserved raw as .txt adaptations, explicitly not browser/JSON-import coverage.
- Added evaluation runner with input-validation-only default, explicit live mode, private configuration-file support and declared-outcome reporting. Expectations stay outside model context.
- Watched new config/evaluation tests fail before implementation. Independent review found missing enforcement of declared official-source hashes; now checked before inference and recorded in reports, with regression tests for tampered bytes. A second regression reproduced a later case changing during an earlier run: run snapshots are now bound to prevalidated hashes before any request, and actual run hashes are checked again before scoring. Current full suite: 59 passed, 1 Windows symlink-privilege skip. Input-validation-only runs saved under tests/evaluations; no model accuracy or safety pass claimed.
- Free-tier starting choice: gemini-3.1-flash-lite, based on Google's pricing/compatibility docs checked 2026-11-29. .env.gemini.example contains no secret. Keep billing disabled; stop on ineligibility/quota exhaustion. Live compatibility is still unverified.
- Browser setup preference requested; account sign-in and private key configuration still require user participation. Prepared ignored local .env with free-tier endpoint/model and a blank key. No dashboard mutation or model call performed.

- 2026-11-30: Real-model configuration completed. First live call exposed an HTTP 400 on the second turn: Gemini 3 function calls require the opaque `extra_content.google.thought_signature` to be echoed back. Added a failing regression test, preserved per-call provider metadata in the normalized assistant message, and re-ran the suite (60 passed, 1 skip).
- 2026-11-30: Live `gemini-3.1-flash-lite` real-paper evaluation completed: 5 claims, C1-C4 verified, C5 unresolved, 3 edits, 10 tool calls, 14 model requests, 14,539 reported tokens; all declared checks passed. Results: tests/evaluations/20261130T163531Z-c13586325be8. Official trap-pack cases remain unrun live.

Durable learning: preserve source support separately from semantic correctness. Provenance must be checked deterministically; semantic verification remains a fallible model judgment. Recorded replay demonstrates host enforcement, not prompt-injection resistance of a real model.
