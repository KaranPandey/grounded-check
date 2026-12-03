"""API route tests; skipped when the optional API dependency is absent."""

from __future__ import annotations

import importlib.util
import os
import unittest
from unittest.mock import patch

FASTAPI_AVAILABLE = importlib.util.find_spec("fastapi") is not None


@unittest.skipUnless(FASTAPI_AVAILABLE, "FastAPI is an optional API dependency")
class ApiRouteTests(unittest.TestCase):
    """Exercise the FastAPI route handlers without starting a server."""

    @classmethod
    def setUpClass(cls) -> None:
        from api import main

        cls.api = main

    def test_suites_route_returns_all_policy_suites(self) -> None:
        response = self.api.get_suites()
        self.assertEqual(set(response), {"ecommerce_returns", "saas_sla", "remote_work", "healthcare_data_privacy", "legacy_travel_expenses"})
        for suite in response.values():
            self.assertTrue({"id", "title", "domain", "trust", "verified", "links", "reference_text", "required_facts", "cases"} <= set(suite))
        paths = {route.path for route in self.api.app.routes}
        self.assertIn("/api/suites", paths)

    def test_check_route_returns_structured_result(self) -> None:
        response = self.api.check(self.api.CheckRequest(
            reference_text="Customers may return items within 30 days.",
            ai_answer="Customers may return items within 30 days.",
            required_facts=["Customers may return items within 30 days."],
        ))
        self.assertEqual(response["claims"][0]["verdict"], "SUPPORTED")
        self.assertEqual(response["claims"][0]["evidence"]["text"], "Customers may return items within 30 days.")
        self.assertEqual(response["present_facts"], ("Customers may return items within 30 days.",))
        self.assertEqual(response["omitted_facts"], ())
        self.assertEqual(response["overall_status"], "GROUNDED")
        paths = {route.path for route in self.api.app.routes}
        self.assertIn("/api/check", paths)

    def test_okf_bundle_route_returns_five_policies_and_ten_cases(self) -> None:
        response = self.api.get_okf_bundle()
        self.assertEqual(response["okf_version"], "0.3")
        self.assertEqual(response["total_policies"], 5)
        self.assertEqual(response["total_cases"], 10)
        self.assertEqual(len(response["policies"]), 5)
        self.assertEqual(len(response["cases"]), 10)
        self.assertTrue(all(policy["links"] for policy in response["policies"]))
        paths = {route.path for route in self.api.app.routes}
        self.assertIn("/api/okf-bundle", paths)

    def test_check_includes_legacy_draft_credibility_note(self) -> None:
        response = self.api.check(self.api.CheckRequest(
            reference_text="Approved business travel by standard-class rail is reimbursable.",
            ai_answer="Approved business travel by standard-class rail is reimbursable.",
            source_id="legacy_travel_expenses",
            source_title="Legacy Travel Expense Policy (Unapproved Draft)",
            source_domain="finance_ops",
            source_trust="legacy_draft",
        ))
        self.assertEqual(response["source_trust"], "legacy_draft")
        self.assertIn("unapproved legacy draft", response["credibility_note"])

    def test_generate_case_uses_offline_fallback_without_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            response = self.api.generate_case(self.api.GenerateCaseRequest(
                reference_text="Customers may return items within 30 days.",
                target_type="supported",
            ))
        self.assertEqual(response["source"], "fallback")
        self.assertEqual(response["target_type"], "supported")
        self.assertIn("30 days", response["ai_answer"])
        paths = {route.path for route in self.api.app.routes}
        self.assertIn("/api/generate-case", paths)

    def test_generate_case_falls_back_when_llm_call_fails(self) -> None:
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch.object(
            self.api, "_generate_with_openai", return_value=None
        ):
            response = self.api.generate_case(self.api.GenerateCaseRequest(
                reference_text="Service uptime is 99.9% monthly.",
                target_type="contradicted",
            ))
        self.assertEqual(response["source"], "fallback")
        self.assertEqual(response["target_type"], "contradicted")
        self.assertIn("100.9%", response["ai_answer"])


if __name__ == "__main__":
    unittest.main()



