"""Standard-library tests for claim grounding and the command-line interface."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from examples.cases import CASES, POLICY_SUITES, REFERENCE_POLICY, REQUIRED_FACTS

from src.checker import check_answer, check_grounding, split_claims
from src.okf_loader import load_okf_bundle


class CheckerExampleTests(unittest.TestCase):
    """Verify labeled policy cases and checker edge cases."""

    def test_all_labeled_cases(self) -> None:
        for name, case in CASES.items():
            with self.subTest(case=name):
                result = check_answer(REFERENCE_POLICY, case["answer"])
                self.assertEqual([claim.verdict for claim in result.claims], case["expected_verdicts"])
                self.assertEqual(result.overall_status, case["expected_overall"])

    def test_conservative_and_splitting_and_noun_list(self) -> None:
        claims = split_claims(
            "Unworn items can be returned within 30 days, and returns include free pickup. "
            "Digital gift cards and clearance items cannot be returned."
        )
        self.assertEqual(len(claims), 3)
        self.assertEqual(claims[0], "Unworn items can be returned within 30 days,")
        self.assertEqual(claims[1], "returns include free pickup.")
        self.assertEqual(claims[2], "Digital gift cards and clearance items cannot be returned.")

    def test_empty_and_whitespace_answer(self) -> None:
        for answer in ("", "   \n  "):
            with self.subTest(answer=repr(answer)):
                result = check_answer(REFERENCE_POLICY, answer)
                self.assertEqual(result.claims, ())
                self.assertEqual(result.overall_status, "EMPTY_ANSWER")

    def test_required_facts_are_reported_as_present_or_omitted(self) -> None:
        answer = "Unworn items may be returned within 30 days of delivery."
        result = check_answer(REFERENCE_POLICY, answer, REQUIRED_FACTS)
        self.assertIn(REQUIRED_FACTS[0], result.present_facts)
        self.assertEqual(result.omitted_facts, tuple(REQUIRED_FACTS[1:]))


class OKFBundleTests(unittest.TestCase):
    """Verify OKF loading, links, case labels, and source credibility."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = load_okf_bundle(Path(__file__).resolve().parents[1] / "knowledge_bundle")

    def test_loads_five_policies_ten_cases_and_all_markdown_links(self) -> None:
        self.assertEqual(len(self.bundle.policies), 5)
        self.assertEqual(len(self.bundle.eval_cases), 10)
        self.assertEqual(len(self.bundle.markdown_links), 17)
        for targets in self.bundle.markdown_links.values():
            for target in targets:
                self.assertTrue(Path(target).is_file())
        self.assertEqual(len(POLICY_SUITES), 5)
        self.assertEqual(len(CASES), 6)

    def test_all_ten_okf_cases_match_expected_verdicts(self) -> None:
        for case in self.bundle.eval_cases.values():
            with self.subTest(case=case.id):
                policy = self.bundle.policies[case.policy_id]
                result = check_grounding(
                    policy.reference_text,
                    case.answer_text,
                    list(policy.required_facts),
                    source_id=policy.id,
                    source_title=policy.title,
                    source_domain=policy.domain,
                    source_trust=policy.trust,
                )
                self.assertEqual(
                    [claim.verdict for claim in result.claims],
                    list(case.expected_verdicts),
                )

    def test_legacy_draft_credibility_note_is_serialized(self) -> None:
        case = self.bundle.eval_cases["legacy_travel_draft_cited"]
        policy = self.bundle.policies[case.policy_id]
        result = check_grounding(
            policy.reference_text,
            case.answer_text,
            source_id=policy.id,
            source_title=policy.title,
            source_domain=policy.domain,
            source_trust=policy.trust,
        )
        self.assertEqual(result.claims[0].verdict, "SUPPORTED")
        self.assertEqual(result.source_trust, "legacy_draft")
        self.assertIn("unapproved legacy draft", result.credibility_note)
        self.assertEqual(result.to_dict()["source_title"], policy.title)
        self.assertEqual(result.to_dict()["credibility_note"], result.credibility_note)

    def test_internal_guideline_note_and_authoritative_source(self) -> None:
        internal = check_grounding("Policy text.", "Policy text.", source_trust="internal_guideline")
        authoritative = check_grounding("Policy text.", "Policy text.", source_trust="authoritative")
        self.assertIn("internal operational guideline", internal.credibility_note)
        self.assertIsNone(authoritative.credibility_note)



class CheckerCliTests(unittest.TestCase):
    """Verify demo output in human-readable and JSON forms."""

    def test_demo_cli_exits_successfully(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "src.cli", "--demo"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("supported: GROUNDED", completed.stdout)
        self.assertIn("contradicted_polarity: NOT_GROUNDED", completed.stdout)

    def test_demo_json_cli_exits_successfully(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "src.cli", "--demo", "--json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        parsed = json.loads(completed.stdout)
        self.assertEqual(parsed["supported"]["overall_status"], "GROUNDED")
        self.assertEqual(parsed["in_between"]["claims"][1]["verdict"], "UNSUPPORTED")


if __name__ == "__main__":
    unittest.main()






