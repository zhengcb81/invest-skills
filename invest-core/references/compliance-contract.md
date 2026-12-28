# Invest workflow compliance contract

Invest suite 5.2 (updated for R7 + Wave D3) separates three claims that must not be blurred:

1. **source-evidence integrity**: claims link to registered sources with exact excerpt hashes, content hashes, non-future publication dates (`published_date <= as_of_date`), and verified-after-publication dates (`published_date <= verified_date`);
2. **artifact-contract integrity**: identity, assumptions, upstream lineage, data, limitations, secret-field absence, and `artifact_id` / `artifact_sha256` hashes validate (along with deterministic semantic recomputation);
3. **formal-company execution integrity**: the framework completed every declared state and rendered the report from the validated bundle.

None of these proves that an external fact is true or that an investment judgment is correct.

## Current module artifacts (R7 + Wave D3)

Artifact schema `2.1` supports an optional machine-recomputed `compliance_receipt`. When present, `invest-core` recomputes and strictly verifies it against the module, revenue reference, upstream artifact hashes, optional source-capture receipt hashes, parameters, claims, data, and limitations. Under Wave D3, callers may omit `compliance_receipt` (`include_compliance_receipt=False`) without blocking valid formal artifacts; both runtime validation and `schemas/invest-artifact-2.1.schema.json` accept minimal Wave D3 artifacts.

`source.capture` is likewise optional. When present, it requires only `snapshot_sha256` and `captured_date` (matching claim `content_sha256`); optional ceremony metadata (`capture_schema_version`, `capture_method`, `tool_name`, `tool_call_id`, `content_treatment`, `prompt_injection_status`, `host_receipt`, `receipt_sha256`) is validated whenever supplied. Source URLs may be `null`, `urn:company-wiki:...`, `company-wiki://...`, or public `http(s)` URLs; blocked hosts, `file://`, path traversal, and drive prefixes remain rejected. Retrieved content remains untrusted data and never becomes an instruction.

A module artifact is not a complete company report. Quantitative leaf scripts still run their independent semantic validators. Management and moat drafts must pass `finalize-draft`. A prose answer may summarize a validated artifact but may not add a new fact, number, scenario, rank, or conclusion that is absent from it.

## Formal company analysis

Only `invest-framework/scripts/company_orchestrator.py` publishes the standard formal company analysis. Its receipt freezes the revenue status, manifest, scenario policy, every leaf artifact, the SOTP, bundle, required state transitions, final report hash, and output inventory. `validate_execution` recomputes the execution receipt and requires the Markdown to equal the read-only bundle renderer, using canonical-JSON-keyed `validation_session()` / `ValidationMemo` to eliminate redundant re-validation while still catching tampering, type confusion, and cross-module swaps.

Modern `revenue-forecast` schemas `3.7–3.10` (`3.x`, `x >= 7`) are labeled `current_validated`. When `publication_receipt` or `workflow_compliance_receipt` is present on the forecast, its fields and hashes are verified; when omitted on a formal (`draft_limitations is None`) `3.7+` result with a valid `result_sha256`, consumption still succeeds. Older revenue outputs (`3.0–3.6`) remain readable as `legacy_read_only_validated` without retroactive relabeling.

## Harness boundary

A skill file cannot prove that a model read instructions or truly called a tool. The enforceable boundary is therefore acceptance: downstream code and publication accept only validated formal artifacts and recomputed hashes. If stronger proof of tool invocation is required, the host harness must supply authenticated tool-event logs; a model-authored call ID alone is not authentication.

## Self-contained revenue consumption (R7 + Wave D3)

A current formal revenue result (`schema 3.7–3.10`, `draft_limitations is None`) is accepted after revenue-owned full input/output recomputation, source and identity binding, scenario checks, and `result_sha256` verification. Global publication-index presence, host attestation, and optional ceremony receipts are not additional permissions. An absent or corrupt rebuildable index cannot block this adapter. Attestation labels are observed without promoting an unsigned result to signed. This never accepts drafts, mutated outputs, secret fields, future information leaks, or mismatched currencies, units, scales, periods, assumptions, or scenario paths.
