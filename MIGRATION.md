# Migration to invest-suite 5.2

## R7 + Wave D3 simplification (revenue schema 3.7–3.10 & artifact schema 2.1)

Wave D3 removed non-substantive research ceremony and schema locks while keeping every core integrity rail intact:

1. **Modern revenue schemas (`3.7–3.10`, `3.x` where `x >= 7`)**: `adapt_revenue` and `revenue_reference` accept all `3.7+` schemas as `current_validated` after RF strong validation (`validate_published_forecast` / `validate_forecast_output`) and `result_sha256` verification. Global publication-index registration and host attestation are never required gates.
2. **Optional ceremony receipts**: `publication_receipt`, `workflow_compliance_receipt`, and artifact `compliance_receipt` are optional; if present they are strictly verified, and if omitted valid formal artifacts still pass both runtime validation and `schemas/invest-artifact-2.1.schema.json`. Explicit drafts (`draft_limitations != null` or `formal_output_mode == "draft"`) remain unconditionally rejected.
3. **Relaxed `source.capture` & source URLs**: `source.capture` is optional; when present, only `snapshot_sha256` and `captured_date` are required (ceremony metadata such as `prompt_injection_status`, `tool_call_id`, `host_receipt`, and `receipt_sha256` are validated only when supplied). `source.url` accepts `null`, `urn:company-wiki:...`, `company-wiki://...`, and public `http(s)` URLs while rejecting blocked hosts, local `file://` URLs, path traversal, and Windows drive prefixes.
4. **Historical verification & memoization**: `verified_date` may be later than `as_of_date` as long as `published_date <= as_of_date` and `published_date <= verified_date`. `validation_session()` and `ValidationMemo` deduplicate identical validations using canonical JSON equality (catching bool/int/float type confusion and cross-module swaps).
5. **Immutable legacy outputs**: Pre-`3.7` revenue outputs and pre-`5.2` artifacts remain readable under their original contracts without mutation or re-hashing.

## From 5.1 to 5.2

1. Keep suite-5.1/artifact-2.0 files immutable. Runtime 5.2 validates them under their original contract without retroactively adding receipts.
2. Rerun current `revenue-forecast` (schema `3.7–3.10`) from frozen source inputs when `current_validated` status is required. Do not hand-add capture or receipt fields to an old output.
3. New revenue references use schema `1.2` and record `current_validated` vs `legacy_read_only_validated` status alongside optional `publication_receipt_sha256` and nullable `workflow_compliance_receipt_sha256`.
4. New module artifacts use schema `2.1`. `create_artifact(..., include_compliance_receipt=True)` remains the default for backwards compatibility; callers may set `include_compliance_receipt=False` for minimal Wave D3 artifacts.
5. Publish a formal company report through `company_orchestrator.py`; its schema-2.1 execution receipt freezes ordered states, leaf artifacts, and the exact renderer output.
6. Leaf business formulas, qualitative schema `2.1`, bundle data `2.1`, comparison model `2.1`, and revenue adapter `1.1` are unchanged.

## From 5.0 to 5.1

1. Keep suite-5.0 artifacts immutable; runtime 5.1+ continues to validate artifact schema `2.0` / suite `5.0.0` under its original semantics.
2. Rerun `revenue-forecast` when a validated growth-driver tree is required. Older revenue outputs (`3.0–3.2`) remain usable but are labeled `legacy_not_available` for this capability.
3. New revenue references and adapters use schema `1.1`/`1.2`; do not hand-build or edit their analysis and summary hashes.
4. New framework bundle data uses schema `2.1` and exposes the frozen growth-driver summary in the report. A frozen revenue forecast must reproduce the complete revenue reference exactly.
5. New moat and management qualitative data uses schema `2.1`. Replace moat-owned revenue parameter registries with revenue-owned `growth_driver_ids`; add management `execution_driver_assessments` only when they map checked facts to existing driver and target IDs.
6. New comparison output uses schema `2.1`. Use `comparison_kind="growth_drivers"` only with validated framework bundles having identical information date, forecast horizon, currency and unit.
7. Financials, valuation and SOTP formulas do not change. Rebuild them only to carry the new immutable revenue reference through the DAG.

## From 4.x to 5.x

Version 5.0 was intentionally breaking because value timing, dimensional semantics, evidence completeness, and bundle reproducibility became hard contracts.

## Required changes

1. Keep the suite-4 artifact immutable. Validate it under schema `1.0`; do not edit its body or hashes.
2. Rebuild from the original validated revenue result. A schema-2 artifact must include a hashed `scenario_manifest`.
3. Financial models must use schema `2.0`. Every line declares input/output dimensions, time basis, metric role, dimension rule, and cash-flow basis when applicable. Add required outputs and accounting identities.
4. Valuation methods must declare typed method taxonomy, metric period, current/exit timing, value basis, and cash-flow basis. Exit values require an explicit discount-rate template.
5. Move all current cash/debt/non-operating adjustments to the post-discount current-value bridge. Historical ratio parameters are not valid balance-sheet adjustments.
6. Use the shared security bridge for diluted shares, ADS ratios, and FX. Do not calculate per-share value in ad hoc report code.
7. SOTP must use one aggregation basis across all parts and declare a complete enterprise-to-equity or equity-level company bridge.
8. Convert management and moat prose into typed facts, checked claims, interpretations or mechanisms, contrary evidence, data gaps, and falsifiers.
9. Historical distribution values must be reported or derived facts with exact evidence and one declared share-count basis.
10. Replace hash-only bundles with the manifest-driven orchestrator so the final output freezes the manifest, revenue result, scenario manifest, all leaf artifacts, bundle, receipt, and Markdown report.

## Behavioral differences to reconcile

- A future exit multiple no longer equals current value; it is discounted to the information date.
- Segment revenue uses `effective_revenue` when the revenue owner supplies it.
- Boolean method weights, NaN/Infinity, silent FX, unknown family labels, unsupported placeholders, and mismatched dimensions now fail.
- Artifact schema-2 validators recompute module output, so editing `data` and merely refreshing generic hashes does not pass.

Run the full gate and compare low/base/high current values before retiring an older workflow:

```powershell
python tools/verify_suite.py --revenue-dir C:\path\to\revenue-forecast --skip-install-check
```
