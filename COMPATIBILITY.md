# Compatibility matrix

| Input or artifact | Runtime 5.2 (R7 + Wave D3) behavior | Guarantees |
|---|---|---|
| Revenue schema `3.7–3.10` (and future `3.x`, `x >= 7`) | fully supported, `current_validated` | self-contained formal revenue validation (`result_sha256` + RF recomputation + formal non-draft check), growth-driver tree lineage; `publication_receipt` and `workflow_compliance_receipt` are optional and verified when present |
| Revenue schema `3.4–3.6` | validated as immutable legacy output (`legacy_read_only_validated`) | growth drivers and target coverage retained under original contract without retroactive upgrade |
| Revenue schema `3.3`, engine `3.4.0` | validated as immutable legacy output (`legacy_read_only_validated`) | ranked growth-driver tree, analysis hash, compact driver summary and exact frozen-forecast lineage |
| Revenue schema `3.2`, engine `3.3.0` | validated as immutable legacy output (`legacy_read_only_validated`) | effective segment revenue, constraints and current target semantics |
| Revenue schema `3.2`, engine `3.2.0` or `3.2.1` | validated as immutable legacy output (`legacy_read_only_validated`) | recognized-revenue fallback when `effective_revenue` is absent |
| Revenue schema `3.1`, engine `3.1.0` | validated as immutable legacy output (`legacy_read_only_validated`) | target coverage retained; measurement basis labeled legacy |
| Revenue schema `3.0`, engine `3.0.0` | validated as immutable legacy output (`legacy_read_only_validated`) | target coverage labeled unavailable rather than assumed absent |
| Invest artifact schema `2.1`, suite `5.2.0` | fully supported | finite JSON, secret-field rejection, immutable hashes, typed semantic validation, scenario manifest, optional `compliance_receipt` (verified when present), optional `source.capture` (requiring `snapshot_sha256` and `captured_date` when present), `null` / `urn:company-wiki:` / `company-wiki://` / `http(s)` source URLs, and module recomputation |
| Invest artifact schema `2.0`, suite `5.1.0` | immutable compatibility validation | original growth-driver propagation and module semantics; no retroactive compliance receipt |
| Invest artifact schema `2.0`, suite `5.0.0` | immutable compatibility validation | original schema-2 semantics; no retroactive growth-driver guarantees |
| Invest artifact schema `1.0`, suite `4.0.0–4.2.0` | structural validation only | identity, evidence, content ID and hash; no retroactive schema-2 guarantees |
| Schema `2.1` with pre-`5.2` suite, schema `2.0` with `5.2`, schema `2.0` with `4.x`, or schema `1.0` with `5.x` | rejected | mixed version contracts are not allowed |

The runtime validates an old immutable output under its original contract. It does not mutate, re-hash, or silently upgrade it. Revenue schema `3.0–3.6` references are explicitly marked `legacy_read_only_validated` for compliance, and schema `3.0–3.2` remain `legacy_not_available` for growth drivers. Under R7 + Wave D3, modern revenue schemas `3.7–3.10` (`3.x` with `x >= 7`) are accepted directly via `result_sha256` + RF strong validation without requiring global publication-index registration, host attestation, or mandatory ceremony receipts.
