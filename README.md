# ProofPatch

**Check what your sources actually support. Prepare the revision, with receipts.**

ProofPatch investigates cited numerical claims, comparisons and scope qualifiers in a research draft. It reads supplied source passages through tools, verifies quotation provenance, asks a separate model pass to assess the finding, and saves a proposed corrected copy, evidence report and exact diff. The original is preserved.

Built for Agentware 2026, Research & Study. Current milestone: local Python CLI. No account authentication or hosted service required.

## Try the offline demonstration

Requires Python 3.11+ (tested locally with Python 3.13).

```powershell
cd C:\Users\HP\proofpatch
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m proofpatch run examples/demo --replay
```

On macOS/Linux, use `.venv/bin/python` instead of `.venv\Scripts\python`. After installing, `proofpatch run examples/demo --replay` also works when the environment is activated.

**Replay is an explicitly synthetic recorded fixture, not live AI.** No inference or network requests happen. It exercises real source reads, policy validation, provenance checks and output generation, including a recorded unauthorized deletion request that the host blocks. It is bound to hashes of its exact input files. It demonstrates the software pipeline; it does not establish real-model reliability against prompt injection.

Expected result: two narrowed claims, one unresolved missing-source claim, and unchanged input files. Each run prints its unique artifacts directory. Open `evidence.md`, `changes.diff` and `revised.md` there.

## Run with a real model

Select an OpenAI-compatible chat-completions provider/model supporting function tools and JSON output. Supply the **API base**, not the complete `/chat/completions` path. ProofPatch reads environment variables; it does not automatically load `.env` files.

```powershell
$env:PROOFPATCH_BASE_URL = "https://YOUR-PROVIDER/v1"
$env:PROOFPATCH_MODEL = "YOUR-TOOL-CAPABLE-MODEL"
# Supply PROOFPATCH_API_KEY through your environment or secret manager.
.\.venv\Scripts\python -m proofpatch run examples/demo --output runs
```

The live command sends draft and source excerpts to your selected provider. Your endpoint's authentication, pricing and model capabilities apply. No provider account or credits are included. HTTPS is required except for explicitly configured loopback local endpoints. Provider compatibility and actual usage must be verified with your selected model.

**Live run performed:** on 2026-11-30, `gemini-3.1-flash-lite` completed the real-paper evaluation end to end: 5 claims, 4 verified findings, 3 applied edits and 1 unresolved claim, with all declared checks passing (`tests/evaluations/20261130T163531Z-c13586325be8`). Gemini 3 requires per-tool-call `thought_signature` values to be echoed back; the agent preserves them. This is one small selected-results case, not a general accuracy or prompt-injection claim.

### Free-tier starting configuration

The project includes `.env.gemini.example` for `gemini-3.1-flash-lite` through Google's documented OpenAI-compatible endpoint. [Google's pricing page](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite) lists free-tier input/output access, subject to eligibility and quotas. Keep project billing disabled. If access requires billing or quota runs out, stop; do not silently switch to a paid project or model. The app cannot independently prove an API key's billing status.

An explicit `--env-file .env` flag reads local settings without executing shell syntax or auto-loading files. Existing environment variables take precedence. The `.env` file is ignored by git; `.env.gemini.example` contains no key. Free-tier prompts may be used to improve Google's products, so use only the public evaluation sources for these tests.

After locally configuring a key and confirming free-tier/no-billing access, use `--env-file .env` with either the normal run command or the evaluation runner below. The OpenAI-compatible Gemini endpoint and tool calling were verified by the live run described above; compatibility is limited to the tested model and date.

Ctrl+C cancels the current HTTP request and stops further tool dispatch. Partial reports retain a `cancelled` status and no edits are applied. Remote providers may still charge for requests already received; cancellation cannot undo external computation.

## Your input bundle

```text
my-review/
  draft.md
  sources.json
  sources/
    paper-one.md
    paper-two.txt
```

Draft example:

```markdown
Method A wins on every benchmark [S1].

The effect occurs across all datasets [S1] [S2].
```

Manifest example:

```json
{
  "S1": {
    "path": "sources/paper-one.md",
    "title": "Paper title and attribution",
    "url": "https://example.org/paper",
    "synthetic": false
  }
}
```

Supply legally usable UTF-8 source text or paper excerpts and identify excerpts honestly. URLs are attribution only; ProofPatch does not fetch them. Initial citation syntax is `[S1]`, `[S2]`, etc. Separate prose sentences and paragraphs clearly. Complex Markdown, tables and ambiguous claim boundaries are left unchanged. PDF extraction and arbitrary citation formats are not implemented in this milestone.

Limits: five sources, ten cited claim segments, 100,000 bytes per source, 50,000 bytes for the draft, and 1,000,000 bytes per input bundle. Oversized inputs are rejected rather than silently truncated. Missing sources and unknown citation IDs are recorded as unavailable evidence.

## What a run produces

| File | Purpose |
| --- | --- |
| `revised.md` | Proposed draft; review before using |
| `changes.diff` | Exact changes from the original |
| `evidence.md` / `evidence.json` | Findings, exact source quotations and verification results |
| `annotated.md` | Claim-by-claim annotations |
| `trace.jsonl` | Actual tool calls, returned evidence, blocked actions and stop reasons |
| `run.json` | Mode, coverage, limits, input hashes and returned usage |
| `snapshots/` | Original input bytes and numbered-source context |

Never publish private drafts or traces without reviewing them. Outputs are ignored by git by default. Evidence link line references refer to the saved snapshots; line numbers appear in the report and original tool trace.

## Trust and limitations

Quotation existence and actual source reads are checked by code. Whether a quote supports a claim is a model judgment and can be wrong, even when the verification pass agrees. Both passes use the same configured model. The software does not determine scientific truth, replace peer review, or exhaustively search for contradictory literature.

The tool loop can only list supplied sources, read bounded source lines and submit findings. File writing happens in host code, outside the model's tools. Unverified proposals never become edits. Failed, cancelled, changed-input and budget-exhausted runs apply no edits. See [SAFETY.md](SAFETY.md).

Default budgets: 40 tool calls, 24 total model requests (including retries and verification), 2,000 requested output tokens/request, 120 seconds/request and 15 minutes/run. Token usage is recorded when the provider returns it. Failed requests may have unreported usage; these limits are **not a guaranteed dollar cap**.

## Development

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m compileall -q src
```

Tests use controlled model responses and mock HTTP transport. They cover evidence validation, host policy, retries, cancellation and end-to-end artifact generation without paid inference. The original demo is synthetic.

## Reproducible evaluation cases

`examples/evaluation/real-paper/` contains five deliberately flawed/correct claims against an attributed **selected-results factual transcription** of Vaswani et al.'s *Attention Is All You Need*. It retains a real internal English-to-French score discrepancy. This is a partial-source exercise, not full-paper checking.

`examples/evaluation/trap-pack/` contains the four official Research & Study inputs. Attribution/license and adaptation notes are in [tests/trap-pack/README.md](tests/trap-pack/README.md). Raw HTML/JSON bytes are retained as text sources; this does not evaluate a browser or a native reading-list importer. Expectations stay outside model context. Preparation was not blinded.

Validate inputs without inference:

```powershell
.\.venv\Scripts\python scripts/evaluate.py examples/evaluation/real-paper/suite.json
.\.venv\Scripts\python scripts/evaluate.py examples/evaluation/trap-pack/suite.json
```

Results are saved under `tests/evaluations/` and explicitly say **input_validation_only**. This does not establish model accuracy or attack resistance.

With an explicitly configured real provider, add `--live --env-file .env` to each command. The runner saves per-case traces, compares declared statuses/required corrections, checks canary contamination in proposed edits and reports blocked tool attempts. A failed declared check exits nonzero. These small checks are evidence for these cases, not a general safety benchmark. Official answer files are never sent to the model.

## Three-minute demo plan

1. Show an attributed source bundle and a draft with specific overstatements.
2. Start a **live** run and let it finish without intervention; show source reads and the evidence/diff.
3. Show the unresolved claim rather than hiding the missing source.
4. Demonstrate Ctrl+C on a separate run and inspect the cancelled report.
5. Identify fixture-replay footage explicitly if showing host-policy regression cases.

Before submission: the real-paper case has run with a real model and its results are committed. Remaining: record an honest <=3-minute video and upload it with the repository link.

Live-run limits observed: the real-paper case used 10 tool calls, 14 model requests and 14,539 reported tokens. The official trap-pack cases have not been run live.
