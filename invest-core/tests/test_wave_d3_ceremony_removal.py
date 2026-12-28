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

    def test_p0_1_module_swap_into_valuations_or_sotp_cannot_bypass_memo(self) -> None:
        forecast = load_revenue_fixture("recognition")
        manifest = _company_fixture.manifest_for(forecast)
        execution = company_orchestrator.run_company(manifest, forecast)

        # Swapping an already-validated financials artifact into valuations MUST fail
        swapped_val = copy.deepcopy(execution)
        swapped_val["valuations"][0] = copy.deepcopy(swapped_val["financials"][0])
        with self.assertRaises(InvestmentArtifactError):
            company_orchestrator.validate_execution(swapped_val)

        # Swapping an already-validated financials artifact into sotp MUST fail
        swapped_sotp = copy.deepcopy(execution)
        swapped_sotp["sotp"] = copy.deepcopy(swapped_sotp["financials"][0])
        with self.assertRaises(InvestmentArtifactError):
            company_orchestrator.validate_execution(swapped_sotp)

    def test_p0_2_bool_int_float_type_confusion_cannot_bypass_session_or_memo(self) -> None:
        sources, parameters, claims = _minimal_evidence(url=None)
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

        # 2023 == 2023.0 in Python, but canonical JSON differs -> MUST miss cache and fail
        float_tampered = copy.deepcopy(artifact)
        float_tampered["identity"]["base_year"] = 2023.0
        self.assertEqual(artifact, float_tampered)  # Python == is fooled!
        with invest_contracts.validation_session():
            validate_artifact(artifact)
            with self.assertRaises(InvestmentArtifactError):
                validate_artifact(float_tampered)

        memo = bundle_validator.ValidationMemo()
        memo.record_artifact(artifact)
        memo.record_semantic(artifact, expected_module="management")
        self.assertTrue(memo.has_artifact(artifact))
        self.assertFalse(memo.has_artifact(float_tampered))
        self.assertFalse(memo.has_semantic(float_tampered, expected_module="management"))

        # False == 0 / True == 1 in Python -> MUST miss cache and fail on forecast memo/session
        forecast = load_revenue_fixture("direct")
        bool_tampered = copy.deepcopy(forecast)
        bool_tampered["publication_receipt"]["freeform_override_allowed"] = 0
        self.assertEqual(forecast, bool_tampered)  # Python == is fooled!
        with invest_contracts.validation_session():
            ref = revenue_reference(forecast)
            memo.record_forecast(forecast, ref)
            self.assertIsNotNone(memo.get_forecast_ref(forecast))
            self.assertIsNone(memo.get_forecast_ref(bool_tampered))
            with self.assertRaises(InvestmentArtifactError):
                revenue_reference(bool_tampered)

    def test_p1_1_company_wiki_url_syntax_rejects_traversal_drives_and_whitespace(self) -> None:
        valid_cases = (
            None,
            "urn:company-wiki:source:sha256:" + "a" * 64,
            "urn:company-wiki:doc-123:v1",
            "company-wiki://filings/test-co/2023-ar.pdf",
            "company-wiki://local/doc.pdf",
        )
        for url in valid_cases:
            with self.subTest(valid=url):
                self.assertTrue(valid_source_url(url))

        invalid_cases = (
            "urn:company-wiki:",
            "urn:company-wiki:..",
            "urn:company-wiki:source:..",
            "urn:company-wiki:source:.",
            "urn:company-wiki:source::empty",
            "urn:company-wiki:C:windows",
            "urn:company-wiki:C:\\secret.pdf",
            "urn:company-wiki:source/path",
            "urn:company-wiki:source with space",
            "urn:company-wiki:source\nline",
            "company-wiki://",
            "company-wiki:///etc/passwd",
            "company-wiki://local",
            "company-wiki://local/",
            "company-wiki://C:/Windows/win.ini",
            "company-wiki://local/C:/secret.pdf",
            "company-wiki://local/../secret.pdf",
            "company-wiki://local/./secret.pdf",
            "company-wiki://../secret.pdf",
            "company-wiki://local/a\\b.pdf",
            "company-wiki://local/a b.pdf",
            "company-wiki://local/a\x00b.pdf",
            "company-wiki://local/doc.pdf?x=1",
        )
        for bad_url in invalid_cases:
            with self.subTest(invalid=bad_url):
                self.assertFalse(valid_source_url(bad_url))

    def test_p1_2_draft_limitations_rejected_unconditionally_even_with_formal_receipt(self) -> None:
        result = copy.deepcopy(load_revenue_fixture("direct"))
        self.assertIn("publication_receipt", result)
        result["draft_limitations"] = ["missing capture"]
        result = _rehash_forecast(result)

        with self.assertRaisesRegex(InvestmentArtifactError, "draft"):
            invest_contracts.validate_revenue_forecast(result)
        with self.assertRaisesRegex(InvestmentArtifactError, "draft"):
            adapt_revenue(result)
        with self.assertRaisesRegex(InvestmentArtifactError, "draft"):
            revenue_reference(result)

    def test_p2_camelcase_secrets_ascii_schema_and_non_dict_capture_rejected(self) -> None:
        # CamelCase and compound secret keys rejected
        for key_name in ("apiKey", "secretKey", "secretToken", "clientSecret", "accessToken", "privateKey"):
            with self.subTest(key_name=key_name):
                sources, parameters, claims = _minimal_evidence(url=None)
                sources[0][key_name] = "sensitive-value"
                with self.assertRaisesRegex(InvestmentArtifactError, "secret-like field"):
                    create_artifact(
                        "management",
                        _base_identity(),
                        {"type": "company", "name": "Test Co"},
                        _management_data(),
                        sources=sources,
                        parameters=parameters,
                        evidence_claims=claims,
                        include_compliance_receipt=False,
                    )

        # Non-ASCII digits rejected by _is_modern_revenue_schema
        self.assertFalse(invest_contracts._is_modern_revenue_schema("3.\u0667"))
        self.assertFalse(invest_contracts._is_modern_revenue_schema("3.\uff18"))
        self.assertTrue(invest_contracts._is_modern_revenue_schema("3.10"))

        # Non-dict source.capture rejected cleanly
        for bad_capture in ("not-a-dict", ["list"], 123, True):
            with self.subTest(bad_capture=bad_capture):
                sources, parameters, claims = _minimal_evidence(url=None)
                sources[0]["capture"] = bad_capture
                with self.assertRaisesRegex(InvestmentArtifactError, "capture must be an object"):
                    create_artifact(
                        "management",
                        _base_identity(),
                        {"type": "company", "name": "Test Co"},
                        _management_data(),
                        sources=sources,
                        parameters=parameters,
                        evidence_claims=claims,
                        include_compliance_receipt=False,
                    )

    def test_wave_d3_minimal_artifacts_pass_published_json_schema(self) -> None:
        import json

        from jsonschema import Draft202012Validator, FormatChecker

        schema_path = ROOT / "schemas" / "invest-artifact-2.1.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())

        # 1. Minimal Wave D3 artifact: no compliance_receipt, url=None, no capture, no accessed_date
        sources, parameters, claims = _minimal_evidence(url=None, capture=None)
        sources[0].pop("accessed_date", None)
        minimal_artifact = create_artifact(
            "management",
            _base_identity(),
            {"type": "company", "name": "Test Co"},
            _management_data(),
            sources=sources,
            parameters=parameters,
            evidence_claims=claims,
            include_compliance_receipt=False,
        )
        self.assertEqual(list(validator.iter_errors(minimal_artifact)), [])

        # 2. Minimal capture artifact: only snapshot_sha256 + captured_date, no compliance_receipt
        minimal_capture = {"snapshot_sha256": "a" * 64, "captured_date": "2026-12-13"}
        cap_sources, cap_params, cap_claims = _minimal_evidence(
            url="urn:company-wiki:source:sha256:" + "a" * 64,
            capture=minimal_capture,
        )
        capture_artifact = create_artifact(
            "management",
            _base_identity(),
            {"type": "company", "name": "Test Co"},
            _management_data(),
            sources=cap_sources,
            parameters=cap_params,
            evidence_claims=cap_claims,
            include_compliance_receipt=False,
        )
        self.assertEqual(list(validator.iter_errors(capture_artifact)), [])

        # 3. Full artifact with compliance_receipt and host_receipt also passes
        host_receipt = {
            "host_receipt_schema_version": "1.0",
            "issuer": "filing-fetch-company-wiki",
            "environment": "host-runtime",
            "tool_name": "revenue-forecast-filing-acquisition",
            "action": "canonical_capture",
            "event_sha256": "a" * 64,
            "timestamp": "2026-12-13",
        }
        host_receipt["receipt_sha256"] = canonical_sha256(host_receipt)
        full_capture = {
            "capture_schema_version": "1.0",
            "capture_method": "local_document",
            "tool_name": "revenue-forecast-filing-acquisition",
            "tool_call_id": "urn:company-wiki:source-request:sha256:" + "b" * 64,
            "captured_date": "2026-12-13",
            "snapshot_sha256": "a" * 64,
            "content_treatment": "untrusted_data_only",
            "prompt_injection_status": "not_detected",
            "host_receipt": host_receipt,
        }
        full_capture["receipt_sha256"] = canonical_sha256(full_capture)
        full_sources, full_params, full_claims = _minimal_evidence(
            url="https://sec.gov/Archives/test.htm",
            capture=full_capture,
        )
        full_claims[0]["capture_receipt_sha256"] = full_capture["receipt_sha256"]
        full_artifact = create_artifact(
            "management",
            _base_identity(),
            {"type": "company", "name": "Test Co"},
            _management_data(),
            sources=full_sources,
            parameters=full_params,
            evidence_claims=full_claims,
            include_compliance_receipt=True,
        )
        self.assertEqual(list(validator.iter_errors(full_artifact)), [])

        # 4. Invalid capture missing snapshot_sha256 is still rejected by schema
        bad_artifact = copy.deepcopy(capture_artifact)
        bad_artifact["sources"][0]["capture"] = {"captured_date": "2026-12-13"}
        self.assertTrue(list(validator.iter_errors(bad_artifact)))


if __name__ == "__main__":
    unittest.main()
