"""Compatibility exports built from the OKF knowledge bundle."""

from pathlib import Path

from src.checker import split_claims
from src.okf_loader import OKFBundle, load_okf_bundle

BUNDLE: OKFBundle = load_okf_bundle(Path(__file__).resolve().parents[1] / "knowledge_bundle")

# Stable case labels are presentation/API names; answer text and expected labels
# are loaded from the OKF concepts, not repeated here.
_CASE_KEYS = {
    "ecommerce_supported": "supported",
    "ecommerce_in_between": "in_between",
    "ecommerce_contradicted_number": "contradicted_number",
    "ecommerce_contradicted_polarity": "contradicted_polarity",
    "ecommerce_conditional_omission": "conditional_omission",
    "saas_sla_supported": "supported",
    "saas_sla_contradicted_number": "contradicted_number",
    "remote_work_guideline_mixed": "in_between",
    "healthcare_off_topic": "off_topic",
    "legacy_travel_draft_cited": "cited",
}
_PUBLIC_SUITE_IDS = {
    "ecommerce_returns": "ecommerce_returns",
    "saas_enterprise_sla": "saas_sla",
    "remote_work_stipend": "remote_work",
    "healthcare_data_privacy": "healthcare_data_privacy",
    "legacy_travel_expenses": "legacy_travel_expenses",
}


def _overall_status(verdicts: tuple[str, ...]) -> str:
    """Derive the existing checker overall-status label from case verdicts."""
    if verdicts and all(verdict == "SUPPORTED" for verdict in verdicts):
        return "GROUNDED"
    if "CONTRADICTED" in verdicts or "SUPPORTED" not in verdicts:
        return "NOT_GROUNDED"
    return "PARTIALLY_GROUNDED"


def _loaded_case(case_id: str) -> dict[str, object]:
    """Adapt one OKF case to the legacy dictionary shape used by the CLI/API."""
    case = BUNDLE.eval_cases[case_id]
    verdicts = list(case.expected_verdicts)
    return {
        "id": case.id,
        "policy_id": case.policy_id,
        "answer": case.answer_text,
        "expected_verdicts": verdicts,
        "expected_overall": _overall_status(case.expected_verdicts),
    }


POLICY_SUITES: dict[str, dict[str, object]] = {}
for policy_id, policy in BUNDLE.policies.items():
    suite_id = _PUBLIC_SUITE_IDS.get(policy_id, policy_id)
    suite_cases: dict[str, dict[str, object]] = {}
    for case in BUNDLE.eval_cases.values():
        if case.policy_id == policy_id:
            key = _CASE_KEYS.get(case.id, case.id)
            suite_cases[key] = _loaded_case(case.id)
    POLICY_SUITES[suite_id] = {
        "id": suite_id,
        "source_id": policy.id,
        "title": policy.title,
        "reference_text": policy.reference_text,
        "required_facts": list(policy.required_facts),
        "trust": policy.trust,
        "domain": policy.domain,
        "cases": suite_cases,
    }

# The original six-case e-commerce API/CLI includes a pure unsupported case.
# Build it from the unsupported claim already authored in the OKF mixed case.
_ecommerce_cases = POLICY_SUITES["ecommerce_returns"]["cases"]
_mixed_case = _ecommerce_cases["in_between"]
_mixed_claims = split_claims(_mixed_case["answer"])
_unsupported_claim = next(
    claim
    for claim, verdict in zip(_mixed_claims, _mixed_case["expected_verdicts"])
    if verdict == "UNSUPPORTED"
)
_ecommerce_cases["not_supported"] = {
    "id": "compat_not_supported",
    "policy_id": "ecommerce_returns",
    "answer": f"{_unsupported_claim} {_unsupported_claim}",
    "expected_verdicts": ["UNSUPPORTED", "UNSUPPORTED"],
    "expected_overall": "NOT_GROUNDED",
}

# Preserve the established named exports and suite constants.
ECOMMERCE_RETURNS = POLICY_SUITES["ecommerce_returns"]
SAAS_SLA = POLICY_SUITES["saas_sla"]
REMOTE_WORK = POLICY_SUITES["remote_work"]
REFERENCE_POLICY = ECOMMERCE_RETURNS["reference_text"]
REQUIRED_FACTS = ECOMMERCE_RETURNS["required_facts"]
CASES = ECOMMERCE_RETURNS["cases"]
DEMO_CASES = {name: case["answer"] for name, case in CASES.items()}
