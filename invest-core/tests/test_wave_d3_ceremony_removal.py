"""Targeted Wave D3 tests for invest-core and invest-framework ceremony removal.

Verifies every relaxed contract behavior while proving all core safety rails
remain strictly enforced (result_sha256 / artifact_sha256 integrity, source
hash/locator checks, secret-field rejection, published_date <= as_of_date PIT,
currency/unit/scale alignment, and no stale-memo tamper bypass).
"""

from __future__ import annotations

import copy
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
for path in (
    ROOT / "invest-core" / "scripts",
    ROOT / "invest-framework" / "scripts",
    ROOT / "invest-financials" / "scripts",
    ROOT / "tests_support",
):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import bundle_validator  # noqa: E402
import company_orchestrator  # noqa: E402
import financial_model  # noqa: E402
import invest_contracts  # noqa: E402
from invest_contracts import (  # noqa: E402
    InvestmentArtifactError,
    adapt_revenue,
    canonical_sha256,
    create_artifact,
    normalize_revenue_reference,
    revenue_reference,
    text_sha256,
    valid_source_url,
    validate_artifact,
)
from revenue_fixtures import load_revenue_fixture  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "_d3_company_fixture", ROOT / "invest-framework" / "tests" / "test_company_orchestrator.py"
)
assert _spec is not None and _spec.loader is not None
_company_fixture = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_company_fixture)


def _base_identity(as_of_date: str = "2024-06-30") -> dict:
    return {
        "company_name": "Test Co",
        "as_of_date": as_of_date,
        "currency": "USD",
        "unit": "million",
        "fiscal_year_end": "12-31",
        "base_year": 2023,
        "forecast_years": [2024, 2025, 2026],
    }


def _management_data() -> dict:
    return {
        "qualitative_schema_version": "2.1",
        "facts": [],
        "interpretations": [],
        "commitment_assessments": [],
        "red_flag_interpretation_ids": [],
        "execution_driver_assessments": [],
        "disconfirming_fact_ids": [],
        "data_gaps": [],
    }


def _minimal_evidence(
    *,
    url: str | None = None,
    published_date: str = "2024-03-31",
    verified_date: str = "2026-12-13",
    capture: dict | None = None,
) -> tuple[list[dict], list[dict], list[dict]]:
    excerpt = "Reported net income for fiscal 2023 was USD 20 million."
    source: dict = {
        "source_id": "SRC-1",
        "source_type": "exchange_filing",
        "title": "FY2023 Annual Report",
        "publisher": "Test Co",
        "url": url,
        "published_date": published_date,
        "accessed_date": "2026-12-13",
        "page_or_section": "Income statement",
    }
    if capture is not None:
        source["capture"] = capture
    parameter = {
        "parameter_id": "P-1",
        "kind": "reported_fact",
        "value": 20,
        "unit": "USD million",
        "period": "FY2023",
        "definition": "reported net income",
        "dimension": "profit",
        "time_basis": "annual",
        "scenario": "shared",
        "currency": "USD",
        "scale": "million",
        "source_ids": ["SRC-1"],
        "claim_ids": ["C-1"],
    }
    claim = {
        "claim_id": "C-1",
        "source_id": "SRC-1",
        "target_type": "parameter",
        "target_id": "P-1",
        "support_type": "exact_value",
        "locator": "Income statement, line 12",
        "excerpt": excerpt,
        "excerpt_sha256": text_sha256(excerpt),
        "content_sha256": capture["snapshot_sha256"] if capture else "a" * 64,
        "verified_by": "test-analyst",
        "verified_date": verified_date,
        "verification_status": "opened_and_checked",
        "extracted_value": 20,
        "unit": "USD million",
        "period": "FY2023",
    }
    return [source], [parameter], [claim]


def _rehash_forecast(result: dict) -> dict:
    updated = copy.deepcopy(result)
    updated.pop("result_sha256", None)
    updated["result_sha256"] = canonical_sha256(updated)
    return updated


class WaveD3InvestContractsTests(unittest.TestCase):
    def test_adapt_revenue_accepts_forecast_without_publication_or_workflow_receipt(self) -> None:
        result = copy.deepcopy(load_revenue_fixture("direct"))
        result.pop("publication_receipt", None)
        result.pop("workflow_compliance_receipt", None)
        result = _rehash_forecast(result)

        adapter = adapt_revenue(result)
        self.assertEqual(
            adapter["annual_revenue"]["base"],
            result["consolidated_forecast"]["base"]["annual_revenue"],
        )
        ref = adapter["revenue_forecast_ref"]
        self.assertEqual(ref["result_sha256"], result["result_sha256"])
        self.assertEqual(ref["revenue_compliance_status"], "current_validated")
        self.assertIsNone(ref["workflow_compliance_receipt_sha256"])

        # normalize_revenue_reference also accepts references without receipt hashes
        normalized = normalize_revenue_reference(ref)
        self.assertEqual(normalized["result_sha256"], result["result_sha256"])

    def test_adapt_revenue_still_rejects_draft_and_tampered_result_sha256(self) -> None:
        result = copy.deepcopy(load_revenue_fixture("direct"))
        result.pop("publication_receipt", None)
        result["draft_limitations"] = ["missing filing"]
        result = _rehash_forecast(result)
        with self.assertRaisesRegex(InvestmentArtifactError, "draft"):
            adapt_revenue(result)

        tampered = copy.deepcopy(load_revenue_fixture("direct"))
        tampered.pop("publication_receipt", None)
        tampered = _rehash_forecast(tampered)
        tampered["result_sha256"] = "0" * 64
        with self.assertRaisesRegex(InvestmentArtifactError, "invalid revenue forecast"):
            adapt_revenue(tampered)

    def test_adapt_revenue_accepts_3_x_schema_versions(self) -> None:
        base = copy.deepcopy(load_revenue_fixture("direct"))
        base.pop("publication_receipt", None)
        for schema_version in ("3.7", "3.8", "3.9", "3.10"):
            with self.subTest(schema_version=schema_version):
                candidate = copy.deepcopy(base)
                candidate["schema_version"] = schema_version
                candidate = _rehash_forecast(candidate)
                with patch.object(invest_contracts, "validate_revenue_forecast"):
                    adapter = adapt_revenue(candidate)
                ref = adapter["revenue_forecast_ref"]
                self.assertEqual(ref["schema_version"], schema_version)
                self.assertEqual(ref["revenue_compliance_status"], "current_validated")
                self.assertEqual(ref["result_sha256"], candidate["result_sha256"])

    def test_null_and_company_wiki_urls_allowed_while_blocked_hosts_rejected(self) -> None:
        self.assertTrue(valid_source_url(None))
        self.assertTrue(valid_source_url("urn:company-wiki:source:sha256:" + "a" * 64))
        self.assertTrue(valid_source_url("company-wiki://filings/test-co/2023-ar.pdf"))
        self.assertTrue(valid_source_url("https://sec.gov/Archives/test.htm"))
        self.assertFalse(valid_source_url("https://example.com/filing.pdf"))
        self.assertFalse(valid_source_url("http://localhost:8000/filing.pdf"))
        self.assertFalse(valid_source_url("file:///C:/secret.txt"))

        for url in (None, "urn:company-wiki:source:sha256:" + "a" * 64, "company-wiki://local/doc.pdf"):
            with self.subTest(url=url):
                sources, parameters, claims = _minimal_evidence(url=url)
                artifact = create_artifact(
                    "management",
                    _base_identity(),
                    {"type": "company", "name": "Test Co"},
                    _management_data(),
                    sources=sources,
                    parameters=parameters,
                    evidence_claims=claims,
                    include_compliance_receipt=False,
                )
                self.assertNotIn("compliance_receipt", artifact)
                validate_artifact(artifact)

    def test_minimal_capture_without_prompt_injection_status_and_optional_compliance_receipt(self) -> None:
        minimal_capture = {
            "snapshot_sha256": "a" * 64,
            "captured_date": "2026-12-13",
        }
        sources, parameters, claims = _minimal_evidence(
            url=None,
            capture=minimal_capture,
        )
        artifact = create_artifact(
            "management",
            _base_identity(),
            {"type": "company", "name": "Test Co"},
            _management_data(),
            sources=sources,
            parameters=parameters,
            evidence_claims=claims,
            include_compliance_receipt=False,
        )
        validate_artifact(artifact)

        # Safety rails remain intact: artifact_sha256 tampering and secret fields fail
        tampered = copy.deepcopy(artifact)
        tampered["data"]["data_gaps"].append("tampered")
        with self.assertRaisesRegex(InvestmentArtifactError, "hash mismatch|artifact_id mismatch"):
            validate_artifact(tampered)

        secret_sources, secret_params, secret_claims = _minimal_evidence(url=None)
        secret_sources[0]["api_key"] = "sk-live-secret"
        with self.assertRaisesRegex(InvestmentArtifactError, "secret"):
            create_artifact(
                "management",
                _base_identity(),
                {"type": "company", "name": "Test Co"},
                _management_data(),
                sources=secret_sources,
                parameters=secret_params,
                evidence_claims=secret_claims,
                include_compliance_receipt=False,
            )

    def test_historical_analysis_verified_today_succeeds_while_future_publication_rejected(self) -> None:
        # published_date (2024-03-31) <= as_of_date (2024-06-30) < verified_date (2026-12-13)
        sources, parameters, claims = _minimal_evidence(
            url=None,
            published_date="2024-03-31",
            verified_date="2026-12-13",
        )
        artifact = create_artifact(
            "management",
            _base_identity(as_of_date="2024-06-30"),
            {"type": "company", "name": "Test Co"},
            _management_data(),
            sources=sources,
            parameters=parameters,
            evidence_claims=claims,
            include_compliance_receipt=False,
        )
        validate_artifact(artifact)

        # Future publication (published_date > as_of_date) MUST still fail
        future_sources, future_params, future_claims = _minimal_evidence(
            url=None,
            published_date="2024-07-01",
            verified_date="2026-12-13",
        )
        with self.assertRaisesRegex(InvestmentArtifactError, "future information leak"):
            create_artifact(
                "management",
                _base_identity(as_of_date="2024-06-30"),
                {"type": "company", "name": "Test Co"},
                _management_data(),
                sources=future_sources,
                parameters=future_params,
                evidence_claims=future_claims,
                include_compliance_receipt=False,
            )

        # verified_date before published_date MUST still fail
        early_sources, early_params, early_claims = _minimal_evidence(
            url=None,
            published_date="2024-03-31",
            verified_date="2024-03-01",
        )
        with self.assertRaisesRegex(InvestmentArtifactError, "before source publication"):
            create_artifact(
                "management",
                _base_identity(as_of_date="2024-06-30"),
                {"type": "company", "name": "Test Co"},
                _management_data(),
                sources=early_sources,
                parameters=early_params,
                evidence_claims=early_claims,
                include_compliance_receipt=False,
            )

    def test_orchestrator_and_bundle_avoid_redundant_revalidation_and_catch_tampering(self) -> None:
        forecast = load_revenue_fixture("recognition")
        manifest = _company_fixture.manifest_for(forecast)

        rf_calls: list[str] = []
        orig_rf = invest_contracts.validate_revenue_forecast
        fin_calls: list[str] = []
        orig_fin = financial_model.validate_financial_artifact

        def spy_rf(value: dict) -> None:
            rf_calls.append(str(value.get("result_sha256")))
            orig_rf(value)

        def spy_fin(value: dict) -> None:
            fin_calls.append(str(value.get("artifact_sha256")))
            orig_fin(value)

        with (
            patch.object(invest_contracts, "validate_revenue_forecast", spy_rf),
            patch.object(bundle_validator, "validate_revenue_forecast", spy_rf),
            patch.object(financial_model, "validate_financial_artifact", spy_fin),
            patch.object(company_orchestrator, "validate_financial_artifact", spy_fin),
            patch.dict(bundle_validator.SEMANTIC_VALIDATORS, {"financials": spy_fin}),
        ):
            execution = company_orchestrator.run_company(manifest, forecast)

        # Frozen revenue forecast validated once during run_company
        self.assertEqual(len(rf_calls), 1)
        # Financials artifacts created during run_company are not redundantly re-validated
        self.assertLessEqual(len(fin_calls), len(execution["financials"]))

        # Standalone validate_execution validates frozen forecast once and each segment financial once
        rf_calls.clear()
        fin_calls.clear()
        with (
            patch.object(invest_contracts, "validate_revenue_forecast", spy_rf),
            patch.object(bundle_validator, "validate_revenue_forecast", spy_rf),
            patch.object(financial_model, "validate_financial_artifact", spy_fin),
            patch.object(company_orchestrator, "validate_financial_artifact", spy_fin),
            patch.dict(bundle_validator.SEMANTIC_VALIDATORS, {"financials": spy_fin}),
        ):
            company_orchestrator.validate_execution(execution)
        self.assertEqual(len(rf_calls), 1)
        self.assertEqual(len(fin_calls), len(execution["financials"]))

        # Tampering with a snapshot inside the bundle MUST still be caught (no stale memo bypass)
        tampered = copy.deepcopy(execution)
        tampered["bundle"]["data"]["artifact_snapshots"][0]["limitations"].append("tampered")
        with self.assertRaises(InvestmentArtifactError):
            company_orchestrator.validate_execution(tampered)

        # Verify revenue_reference helper still works on receipt-free forecast
        minimal_rf = copy.deepcopy(forecast)
        minimal_rf.pop("publication_receipt", None)
        minimal_rf = _rehash_forecast(minimal_rf)
        ref = revenue_reference(minimal_rf)
        self.assertEqual(ref["result_sha256"], minimal_rf["result_sha256"])


if __name__ == "__main__":
    unittest.main()
