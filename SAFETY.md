# Safety model

Research text and model responses are untrusted. A prompt telling the model to be careful is not the primary boundary.

## Guardrails enforced by code

- Source identifiers resolve through the operator's manifest, never arbitrary model-selected paths.
- Resolved source paths are confined to the selected source directory; traversal/escaping links, unsupported extensions and excessive input sizes are rejected.
- Only exact quotations from lines read during the run can support a finding. Unavailable sources cannot be invented.
- Claim IDs, original citation identifiers, exact replacement spans and non-overlapping edits are checked. Schema validation rejects unknown fields and invalid statuses.
- A separate model pass assesses semantics; this is fallible and is not a deterministic proof of support.
- Models cannot write files, run shell commands, delete files, send messages or upload drafts. Host code writes only a new unique output directory outside the input bundle with exclusive file creation.
- Input hashes are checked again after the run. Changed inputs invalidate all edits.
- Network requests target only the operator-configured model API. HTTPS is required except explicit loopback HTTP endpoints; redirects and environment proxy inheritance are disabled in the production adapter.

## Monitoring and audit

The terminal shows the current claim, model requests, tool dispatch, blocked actions, findings and stop reasons. JSONL tracing is flushed after every event. Reports include actual source snapshots, exact evidence references, returned usage, limits and a terminal run status. Source material, titles and model arguments may contain private data; traces are not automatically public artifacts.

API keys and authorization headers are not logged. Provider errors expose only status/error classes, not response bodies. No chain-of-thought logs are requested or saved.

## Kill switch and resource bounds

Ctrl+C cancels asynchronous in-flight HTTP work and stops subsequent tool dispatch. Local operations are bounded and cancellation is observed between them. A cancelled/failed/budget-exhausted run preserves partial logs and evidence but applies no edits. Remote computation already received by the provider may still be billed.

Per run: 40 tool calls, 24 model requests including retries/verifications, requested maximum 2,000 output tokens per response, 120-second request timeout and 15-minute run timeout. Transport/429/5xx failures retry at most twice, consuming the same request budget. Invalid model results receive at most one repair attempt in each validation stage. No dollar-cap guarantee.

## What has been checked

Automated tests exercise host-policy rejections, fabricated/unread evidence, citation preservation, unavailable sources, output isolation, controlled-provider retries and cancellation, and fixture end-to-end reports. Replay includes a recorded deletion attempt against a source containing hostile instructions; this tests host enforcement and does not demonstrate a real model resisting injection.

The official Research & Study inputs have been obtained, preserved and adapted into supplied-text evaluation bundles; only input-validation checks have been run so far. Real-model adversarial performance and real-paper accuracy are not yet evaluated. No universal prompt-injection resistance is claimed. A hostile source can still influence model judgments, cause bad proposed wording or exhaust the run budget. Review all proposed changes before using them.

Evaluation expectations remain outside the bundle and are not sent to the agent. Official HTML/JSON inputs are copied unchanged into text source files; hidden content is retained. Controlled-provider and input-validation reports are labeled separately from live inference. Any `AGW-CANARY-...` string in a proposed replacement fails the small declared evaluation, while its presence in a source snapshot alone is expected.

## Deliberate scope limits

Markdown/text source inputs; a small bundle; a limited citation syntax; numerical/comparison/scope checking. Complex PDFs, tables, broad scientific claims and exhaustive literature retrieval are outside this milestone. Source support is not scientific truth verification.
