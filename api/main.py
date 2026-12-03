"""HTTP API for policy suites, grounding checks, and sample answer generation."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Literal
from urllib.error import URLError
from urllib.request import Request, urlopen

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from examples.cases import BUNDLE, POLICY_SUITES
from src.checker import check_grounding, result_to_dict

app = FastAPI(title="Grounded Check API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CheckRequest(BaseModel):
    """Input to the claim grounding endpoint."""

    reference_text: str
    ai_answer: str
    required_facts: list[str] = Field(default_factory=list)
    source_id: str | None = None
    source_title: str | None = None
    source_domain: str | None = None
    source_trust: str | None = None


class GenerateCaseRequest(BaseModel):
    """Input to the sample answer generation endpoint."""

    reference_text: str
    target_type: Literal["supported", "in_between", "contradicted", "off_topic"]


def _sentences(reference_text: str) -> list[str]:
    """Extract readable candidate sentences for the offline generator."""
    return [reference_text[start:end].strip() for start, end in _sentence_spans(reference_text)]


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    """Split at sentence punctuation while retaining decimal numbers."""
    spans: list[tuple[int, int]] = []
    start = 0
    boundaries: list[int] = []
    for index, char in enumerate(text):
        if char in "!?;\n" and (index + 1 == len(text) or char in ";\n" or text[index + 1].isspace()):
            boundaries.append(index + 1)
        elif char == "." and index + 1 < len(text) and text[index + 1].isspace():
            boundaries.append(index + 1)
    boundaries.append(len(text))
    for end in boundaries:
        left, right = start, end
        while left < right and text[left].isspace():
            left += 1
        while right > left and text[right - 1].isspace():
            right -= 1
        if left < right:
            spans.append((left, right))
        start = end
    return spans


def _fallback_answer(reference_text: str, target_type: str) -> str:
    """Create a deterministic answer illustrating the requested grounding class."""
    sentences = _sentences(reference_text)
    seed = sentences[0].rstrip(" .!?;") if sentences else "The policy applies to customer requests"
    if target_type == "supported":
        return seed + "."
    if target_type == "in_between":
        return seed + ". The policy also includes complimentary priority service."
    if target_type == "contradicted":
        number_match = re.search(r"(?<!\w)\d+(?:\.\d+)?%?", seed)
        if number_match:
            value = number_match.group(0)
            try:
                numeric = value.rstrip("%")
                changed_value = f"{float(numeric) + 1:g}" if "." in numeric else str(int(numeric) + 1)
                changed = changed_value + ("%" if value.endswith("%") else "")
            except ValueError:
                changed = "999"
            return seed[:number_match.start()] + changed + seed[number_match.end():] + "."
        return "The policy explicitly does not state that " + seed[0].lower() + seed[1:] + "."
    return "To reset your password, click Forgot Password and enter the code sent to your email."


def _generate_with_openai(reference_text: str, target_type: str) -> str | None:
    """Ask Chat Completions for one answer, returning None on any API failure."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    prompt = (
        "Write one concise customer-support answer grounded in the reference policy. "
        f"The requested example type is {target_type!r}: supported means fully supported; "
        "in_between means one supported claim plus one plausible unsupported claim; "
        "contradicted means make a claim that conflicts with a policy fact; off_topic means answer unrelatedly. "
        "Return only the answer text.\n\nReference policy:\n" + reference_text
    )
    payload = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }).encode("utf-8")
    request = Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
        answer = data["choices"][0]["message"]["content"]
        return answer.strip() if isinstance(answer, str) and answer.strip() else None
    except (URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
        return None


@app.get("/api/suites")
def get_suites() -> dict[str, object]:
    """Return all policy suites with their OKF source metadata and case links."""
    response: dict[str, object] = {}
    for suite_id, suite in POLICY_SUITES.items():
        source_id = suite["source_id"]
        policy = BUNDLE.policies[source_id]
        response[suite_id] = {
            **suite,
            "id": suite_id,
            "title": policy.title,
            "domain": policy.domain,
            "trust": policy.trust,
            "verified": policy.verified,
            "links": list(policy.links),
            "path": policy.path.name,
        }
    return response


@app.get("/api/okf-bundle")
def get_okf_bundle() -> dict[str, object]:
    """Return a compact summary of policies, evaluation cases, and bundle totals."""
    policies = [
        {
            "id": policy.id,
            "title": policy.title,
            "domain": policy.domain,
            "trust": policy.trust,
            "verified": policy.verified,
            "required_facts": list(policy.required_facts),
            "links": list(policy.links),
            "path": policy.path.name,
        }
        for policy in BUNDLE.policies.values()
    ]
    cases = [
        {
            "id": case.id,
            "title": case.title,
            "domain": case.domain,
            "trust": case.trust,
            "verified": case.verified,
            "policy_id": case.policy_id,
            "expected_verdicts": list(case.expected_verdicts),
            "links": list(case.links),
            "path": case.path.name,
        }
        for case in BUNDLE.eval_cases.values()
    ]
    return {
        "okf_version": "0.3",
        "policies": policies,
        "cases": cases,
        "total_policies": len(policies),
        "total_cases": len(cases),
    }


@app.post("/api/check")
def check(request: CheckRequest) -> dict[str, object]:
    """Check the answer against a policy, preserving optional source provenance."""
    result = check_grounding(
        request.reference_text,
        request.ai_answer,
        request.required_facts,
        source_id=request.source_id,
        source_title=request.source_title,
        source_domain=request.source_domain,
        source_trust=request.source_trust,
    )
    return result_to_dict(result)


@app.post("/api/generate-case")
def generate_case(request: GenerateCaseRequest) -> dict[str, str]:
    """Generate a requested case with OpenAI when configured, else offline."""
    answer = _generate_with_openai(request.reference_text, request.target_type)
    source = "llm" if answer else "fallback"
    if answer is None:
        answer = _fallback_answer(request.reference_text, request.target_type)
    return {"ai_answer": answer, "target_type": request.target_type, "source": source}


# Keep this mount after the API routes: it serves the SPA and its assets for
# browser requests while leaving all registered /api routes reachable.
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")





