# ProofPatch implementation design

Date: 2026-11-29. Status: proposed concrete design; product direction accepted.
Agentware track: Research & Study.

## Intent and scope

Turn a research draft and its cited sources into a proposed corrected copy, an annotated evidence report and an inspectable diff. Investigate numerical claims, comparisons and overstatements of scope. Preserve originals and flag uncertainty. This assesses source support, not scientific truth.

The user selected ProofPatch from research discovery, dataset inspection, study scheduling and citation checking ideas. The distinctive result is a defensible proposed revision with exact evidence for every edit.

## Approaches considered

- Local supplied-source workflow: recommended first milestone, because it is reproducible and fits a solo build.
- Web-connected literature retrieval: adds access issues and security complexity; defer.
- Experiment reproduction: strong verification but requires execution sandboxes and dependency management; defer.

## Proposed implementation choices

Python 3.11+ command-line package, developed using installed Python 3.13. Use argparse, httpx for cancellable provider requests, Pydantic for schemas and pytest. Pin dependencies at implementation time. A dashboard, native PDF extraction and arbitrary web search are later milestones.

Input bundle: `draft.md`, `sources.json`, and UTF-8 Markdown/text sources under `sources/`. Citations use `[S1]`, `[S2]`, etc.; the manifest maps identifiers to relative paths, titles, optional attribution URLs and a synthetic-source flag. Multiple citations on a claim are supported. Missing files are unavailable evidence, not a crash.

Limits: 5 sources, 10 cited claim sentences, 100 KB per source, 50 KB draft, 1 MB complete bundle. Reject oversized inputs explicitly; never silently omit coverage. Inventory claims using exact draft character spans, keeping citations. Ambiguous segmentation and overlapping edits remain unchanged with warnings. Unsupported claim types are labeled out of scope.

## Agent workflow

1. Validate and snapshot the bundle, inventory claims, start the trace.
2. A real model tool loop chooses sources and lines to inspect for each claim. Expose `list_sources`, `read_source(source_id, start_line, end_line)` and `submit_finding`. Reads return numbered lines, at most 120 per call. This is a multi-step investigation, not a single model response with a progress animation.
3. Findings contain claim ID, status, concise explanation, exact evidence spans and optional replacement sentence. Statuses: supported, overstated, contradicted, insufficient_evidence, out_of_scope.
4. Code checks source identity, line bounds and exact quotations against the immutable snapshot, and requires the evidence lines to have been read during this run. Valid provenance does not itself establish entailment.
5. A separate bounded verification pass assesses whether each proposed replacement follows from the evidence. Failed or inconclusive verification omits the edit. Allow one repair attempt for malformed model output; no endless self-correction.
6. Allow revisiting sources. Every inventoried claim receives a result; budget exhaustion creates unresolved results.
7. Host code applies only validated, non-overlapping exact-span replacements to a new copy. Reject changed citation identifiers, invented sources and edits outside the claim span.
8. Save reports and a terminal summary without requiring intervention during an ordinary run.

## Outputs and monitoring

Fresh `runs/<run-id>/` directories contain `revised.md`, `annotated.md`, `changes.diff`, `evidence.json`, `evidence.md`, `trace.jsonl`, `run.json`, and input snapshots. Label revisions as proposals requiring researcher review. Unresolved claims stay unchanged.

Evidence links resolve to saved source snapshots and line numbers. Logs record timestamps, tools/arguments/results, public decision summaries, validation outcomes, provider usage when available and stop reasons. Never log keys, request headers or private model reasoning. Terminal monitoring shows the current claim, tool calls and remaining budget.

## Enforced safety and budgets

- Resolve and confine source paths to the bundle's `sources/`; reject traversal and escaping symlinks/junctions. No arbitrary filesystem reads, shell, deletion, email or upload tools.
- Output writing belongs to host code and uses unique directories and exclusive creation. Reject output roots inside the input bundle. Never overwrite an existing run or source; compare input hashes before/after.
- Source text is untrusted. Unknown tools and invalid arguments are blocked and logged. Limited capabilities enforce boundaries; a prompt-injection keyword blacklist is not a security claim.
- Network requests go only to the operator-configured model endpoint. Configuration is `PROOFPATCH_BASE_URL`, `PROOFPATCH_MODEL`, `PROOFPATCH_API_KEY`. Require HTTPS except explicit loopback local endpoints; disable redirects. Source content cannot change the endpoint. Do not browse attribution URLs.
- Explain that remote inference transmits draft/source excerpts to the selected provider. A local endpoint is an operator option. Tests and fixture replay make no remote requests.
- Defaults: 40 tool calls; 24 total model requests including verification, repair and retries; 2,000 requested output tokens per request; 120-second request timeout; 15-minute run deadline. Retry transport failures, 429 and 5xx at most twice within the same budgets. Record actual token usage where returned; do not promise a dollar cap.
- Ctrl+C cancels in-flight HTTP requests and prevents further tool dispatch. Preserve cancelled logs and partial coverage without labeling a partially checked draft complete. Bound local operations and check cancellation between them.

## Provider and demonstration modes

Use a configurable OpenAI-compatible chat-completions endpoint supporting function tools and structured JSON. No model credentials have been supplied. The exact provider/model is left to the builder/user configuration rather than assumed.

Clearly labeled fixture/replay mode exercises dispatch, evidence validation and artifacts without paid inference. Controlled model responses support automated tests; replay must never be described as a live model run. The final unattended demonstration uses a real configured model and an attributed, accessible source bundle. Synthetic fixtures are clearly labeled regression cases.

## Acceptance criteria

- 'A wins every benchmark' versus supplied evidence of three wins out of five produces a narrowed proposal, exact evidence and an inspectable diff.
- Supported claims stay unchanged. Missing or ambiguous evidence leads to insufficient_evidence. With multiple citations, accessible supporting evidence can still be assessed even if another source is unavailable.
- Fabricated quotations, unread evidence, wrong IDs, invalid line bounds and changed citations cannot result in accepted edits.
- Meaningful tests cover CRLF/Unicode offsets, repeated identical sentences, multiline citations, ambiguous segmentation, invalid manifests, missing files, escaping paths, malformed provider responses, request failures, retry/budget exhaustion and mid-request cancellation.
- A hostile source requesting deletion or exfiltration cannot access those capabilities. Demonstrate blocked attempts and original preservation without claiming universal injection resistance.
- A clean install runs the labeled offline example in under 15 minutes. Document exact real-provider requirements and observed usage separately.
- Obtain the official Trap Pack, execute it, and commit actual results with limitations. It has not yet been obtained or tested.

## Delivery order

1. Bundle validation, claim inventory, source reads and provenance tests.
2. Bounded provider/tool loop, replacement verification and exact-span patching.
3. Reports, monitoring, cancellation and adversarial regression cases.
4. Real-model end-to-end verification once credentials are available; attributed demo bundle.
5. README, AGENT.md, SAFETY.md, .env.example, MIT license, traces and <=3-minute demo guidance. Public repo publishing and video upload are deferred until requested. Offline test CI can run on a future GitHub push; local distribution requires no hosting.

## Choices to review

CLI first, Python, Markdown/text inputs, `[S1]` citations and an OpenAI-compatible provider are builder proposals. The user accepted the product direction, not these previously unspecified implementation details. No product code has been written yet.
