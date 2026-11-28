# Agent architecture

Track: Research & Study. Goal: proposed evidence-backed research-draft revisions.

`bundle.py` validates/snapshots supplied UTF-8 text and inventories exact claim spans. `evidence.py` exposes bounded source reads and enforces provenance. `agent.py` runs a budgeted multi-step model investigation for each claim, followed by an independent-context verification pass. `artifacts.py` preserves inputs and produces readable evidence, a diff and a revised copy. `provider.py` handles configured remote/local inference; `replay.py` is explicitly labeled deterministic fixture replay.

## Tools

- `list_sources()`: source titles, availability, line counts and fixture status.
- `read_source(source_id, start_line, end_line)`: up to 120 lines from a validated source snapshot.
- `submit_finding(...)`: a schema-checked claim assessment and optional proposed sentence.

There are no shell, delete, send, upload, web-search or arbitrary path tools. Provider credentials exist only in the HTTP adapter. A model cannot select a different endpoint. Tool outcomes and public explanations are traced; private reasoning is neither requested nor logged.

Statuses: supported, overstated, contradicted, insufficient_evidence, out_of_scope. The latter two never produce edits. A conclusive finding must contain actual source evidence; every candidate edit needs a separate successful verification pass. The original citation identifiers and exact host-inventoried replacement boundaries must be preserved.

## Models and infrastructure

The operator selects an OpenAI-compatible chat-completions provider using environment configuration. No model choice/account is bundled; no live provider has yet been verified. Both investigation and verification use that configured model with separate contexts, so their errors may correlate. Dependencies: Python, httpx, Pydantic; pytest for development. No agent framework or MCP server is required.

Fixture mode uses synthetic papers and an input-bound recorded response transcript. It establishes host behavior, not model quality. Tests similarly use controlled responses and mock HTTP transport. Source/trace files remain local apart from excerpts transmitted during explicitly selected live inference.
