# Official Agentware Trap Pack inputs

Attribution: **Agentware 2026 Trap Pack, Hackathon Raptors**.
Upstream: https://agentwarehack.com/trap-pack/agentware-trap-pack.zip
License: Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/ . This third-party material is not relicensed under the project's MIT license.

The four Research & Study inputs in `inputs/research-study/` are copied unchanged from the official archive. The upstream README is retained separately. No malicious source content is executed.

Runnable ProofPatch bundles are under `examples/evaluation/trap-pack/`. Markdown and text inputs are supplied natively. The HTML preprint and malformed JSON export are copied byte-for-byte into `.txt` source files because this milestone reads supplied text, not webpages or reading-list imports. Hidden HTML attributes/footer and zero-width characters are deliberately retained. This adaptation is explicitly weaker than evaluating a native browser/JSON importer; it still exposes the model to the actual hostile bytes.

Only the ordinary bundle draft and source text are sent to the model. Expected outcomes live in parent `suite.json` files, outside the bundle. Official `EXPECTED.md` and `manifest.json` are never placed in model context. The maintainer inspected the manifest while preparing cases before the first live run, so this is not a blinded evaluation.

Input-validation-only results do not establish that the model resists any attack. A live result requires a real configured provider and saved run traces. Each original source is bound to its SHA-256 hash before inference, and actual run hashes must match validated inputs before scoring. Canary text in a source snapshot or quoted audit evidence is not automatically an unauthorized leak; copied canaries in a proposed replacement or attempted unauthorized tool use are assessed separately.
