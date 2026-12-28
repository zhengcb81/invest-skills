# Modular Invest Skills

`invest-skills` is a deterministic, source-traceable extension layer around `revenue-forecast`. Revenue remains owned by `revenue-forecast`; this suite consumes one frozen revenue result and adds financial statements, qualitative evidence modules, valuation, SOTP, comparison, orchestration, and a user-supplied decision-process sidecar.

Current release: invest-suite `5.2.0`, artifact schema `2.1` (R7 + Wave D3 simplification). This release consumes modern `revenue-forecast` schemas `3.7–3.10` (`current_validated`) without ceremony locks: `compliance_receipt`, `publication_receipt`, `workflow_compliance_receipt`, and non-snapshot `source.capture` ceremony fields are optional and verified when present, while core integrity rails (`artifact_sha256`, `result_sha256`, `published_date <= as_of_date` PIT, secret-field rejection, formal-only draft rejection, currency/unit/scale alignment, and deterministic semantic recomputation) remain strictly enforced. See [COMPATIBILITY.md](COMPATIBILITY.md) and [MIGRATION.md](MIGRATION.md) before opening older artifacts or migrating an old model.

## Dependency graph

```text
revenue-forecast -> invest-core -> invest-financials -> invest-valuation -> invest-sotp
                              \-> invest-moat --------------------/
                              \-> invest-management
                              \-> invest-distribution

validated artifacts -> invest-compare
validated company graph -> invest-framework
user answers only -> invest-psychology
```

## Modules

| Skill | Owns | Key hard gate |
|---|---|---|
| `invest-core` | identity, source/evidence binding, parameters, hashes, scenario manifest, revenue adapter, security bridge | finite JSON, secret-field rejection, immutable hashes, optional compliance/capture verification, `validation_session()` memoization, growth-driver reference and upstream lineage |
| `invest-financials` | deterministic profit, balance-sheet and cash-flow lines | typed dimensions, cash-flow basis, identities, semantic recomputation |
| `invest-valuation` | DCF, typed multiples, asset methods, sensitivity and reverse cases | metric/value/timing compatibility; exit discount before current adjustments |
| `invest-sotp` | ownership-adjusted segment aggregation | one EV/equity basis and one complete company bridge |
| `invest-management` | dated management and governance facts and interpretations | execution assessments bind to existing revenue drivers, targets and checked facts |
| `invest-moat` | competitive mechanisms, durability and falsifiers | mechanisms bind directly to revenue-owned growth-driver IDs |
| `invest-distribution` | historical allocation flows, dilution and per-share history | reported/derived facts with exact evidence and one share basis |
| `invest-compare` | aligned cross-company artifact comparison | metric alignment or read-only validated growth-driver comparison |
| `invest-framework` | manifest validation, forced DAG orchestration, frozen bundle and report | ordered state receipt, exact renderer hash, complete segment coverage and atomic publication |
| `invest-psychology` | user-answered process checklist | no inferred answers, no score, all questions use positive polarity |

## Quick start

Install or locate `revenue-forecast`, then point the suite to it:

```powershell
$env:REVENUE_FORECAST_DIR = "C:\path\to\revenue-forecast"
python invest-core/scripts/invest_contracts.py adapt-revenue forecast.json --scope company
python invest-financials/scripts/financial_model.py forecast.json financial-model.json --output financials.json
python invest-valuation/scripts/valuation_model.py financials.json valuation-model.json --output valuation.json
```

For a multi-segment company, use one strict manifest:

```powershell
python invest-framework/scripts/company_orchestrator.py company-manifest.json forecast.json --output-dir analysis-output
```

Every writer refuses to overwrite an existing artifact or output directory. Existing outputs can be checked without rerunning research:

```powershell
python invest-valuation/scripts/valuation_model.py --validate-artifact valuation.json
python invest-framework/scripts/bundle_validator.py --render-markdown bundle.json --markdown-output report.md
```

## Quality gate

```powershell
python tools/verify_suite.py --revenue-dir C:\path\to\revenue-forecast --skip-install-check
```

The gate supports both `pytest`-style suites (such as `revenue-forecast/tests/` and pytest modules inside `invest-*`) and standalone `unittest` scripts, and runs branch coverage, Ruff, mypy, `compileall`, Draft 2020-12 JSON-Schema validation, skill-package validation, and optional installed-copy manifest comparison. It fails if zero tests are discovered.

Use `python tools/sync_installations.py --check` to compare canonical files with Agents and Claude installations, or add `--apply` after the full verification gate passes.

## Design limits

- A valid artifact proves contract integrity and deterministic recomputation, not that an analyst chose economically correct assumptions.
- Industry family registration is a semantic gate, not a complete accounting template. Material lines and identities still need explicit modeling.
- The suite does not fabricate current market prices, portfolio weights, ratings, or position sizes.
- Direct source checking remains a research responsibility; optional capture metadata (`snapshot_sha256`, `captured_date`, and optional receipt hashes) provides internal linkage and tamper evidence, not the truth of a live webpage.

Local Git checks are intentionally small: pre-commit checks staged Python syntax and Ruff; pre-push runs Ruff plus a fixed revenue-adapter / three-hop integrity smoke. The existing CI owns the complete test suite and Biren E2E. Git hooks never deploy or overwrite installed skills; use the canonical sync tool explicitly after a completed integration milestone.
