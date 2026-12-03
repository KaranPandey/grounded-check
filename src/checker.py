"""Deterministic claim-level grounding checks using the Python standard library."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Literal

Verdict = Literal["SUPPORTED", "CONTRADICTED", "UNSUPPORTED", "OFF_TOPIC"]

# Named heuristic thresholds. These are initial defaults, not calibrated guarantees.
SUPPORT_THRESHOLD = 0.65
CONTRADICTION_THRESHOLD = 0.45
POLARITY_REFERENCE_COVERAGE = 0.60
OFF_TOPIC_DOCUMENT_OVERLAP = 0.10

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "by", "for", "from", "had", "has", "have", "in", "into", "is", "it",
    "its", "of", "on", "or", "that", "the", "their", "then", "there",
    "these", "this", "those", "to", "was", "were", "will", "with", "within",
}
_NEGATIONS = {"not", "no", "never", "cannot", "cant", "wont", "without", "neither"}
_NEGATION_EXPANSIONS = {
    "can't": "cannot", "cannot": "cannot", "won't": "will not",
    "isn't": "is not", "aren't": "are not", "doesn't": "does not",
    "don't": "do not", "didn't": "did not", "wasn't": "was not",
    "weren't": "were not", "shouldn't": "should not", "wouldn't": "would not",
    "couldn't": "could not", "non-refundable": "not refundable",
    "nonreturnable": "not returnable", "non-returnable": "not returnable",
}
_NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "thirty": "30", "sixty": "60",
}
_AUXILIARIES = {
    "am", "are", "be", "been", "being", "can", "cannot", "could", "did",
    "do", "does", "had", "has", "have", "is", "may", "might", "must",
    "shall", "should", "was", "were", "will", "would",
}
_POLICY_VERBS = {
    "accept", "allow", "apply", "arrive", "begin", "charge", "cover", "include",
    "issue", "process", "provide", "refund", "return", "ship", "take", "receive",
}


@dataclass(frozen=True)
class EvidenceSpan:
    """A sentence from the reference that was considered as evidence."""

    text: str
    start: int
    end: int
    score: float


@dataclass(frozen=True)
class ClaimResult:
    """Verdict and explanation for one answer claim."""

    claim: str
    verdict: Verdict
    reason: str
    evidence: EvidenceSpan | None
    score: float


@dataclass(frozen=True)
class RequiredFactResult:
    """Whether a required fact is represented in the answer."""

    fact: str
    present: bool
    matched_claim: str | None
    score: float


@dataclass(frozen=True)
class CheckResult:
    """Complete result for one answer against one reference."""

    claims: tuple[ClaimResult, ...]
    required_facts: tuple[RequiredFactResult, ...]
    present_facts: tuple[str, ...]
    omitted_facts: tuple[str, ...]
    overall_status: str
    source_id: str | None = None
    source_title: str | None = None
    source_domain: str | None = None
    source_trust: str | None = None
    credibility_note: str | None = None

    def to_dict(self) -> dict[str, object]:
        """Convert this result to a JSON-serializable dictionary."""
        return asdict(self)

def _expand_negations(text: str) -> str:
    """Expand selected negations without interpreting arbitrary un- prefixes."""
    result = text.lower()
    for source, target in sorted(_NEGATION_EXPANSIONS.items(), key=lambda pair: -len(pair[0])):
        result = re.sub(rf"\b{re.escape(source)}\b", target, result)
    result = re.sub(r"\bwon\s+t\b", "will not", result)
    return result


def _normalize(text: str) -> list[str]:
    """Return normalized tokens, retaining numeric values and units."""
    expanded = _expand_negations(text)
    tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+", expanded.lower())
    normalized = [_NUMBER_WORDS.get(token, token) for token in tokens]
    # Small plural normalization improves overlap without a third-party stemmer.
    return [token[:-1] if len(token) > 4 and token.endswith("s") and token not in {"business"} else token for token in normalized]


def _content_tokens(text: str) -> set[str]:
    """Return unique meaningful tokens for simple lexical alignment."""
    return {token for token in _normalize(text) if token not in _STOPWORDS and len(token) > 1}


def _sentences(text: str) -> list[tuple[str, int, int]]:
    """Split reference text into sentence spans while preserving offsets."""
    spans: list[tuple[str, int, int]] = []
    start = 0
    boundaries: list[int] = []
    for index, char in enumerate(text):
        if char == "\n" or char == ";":
            boundaries.append(index + 1)
        elif char in "!?" and (index + 1 == len(text) or text[index + 1].isspace()):
            boundaries.append(index + 1)
        elif char == "." and index + 1 < len(text) and text[index + 1].isspace():
            # Decimal points (for example, 99.9) are followed by a digit and
            # must not be treated as sentence boundaries.
            boundaries.append(index + 1)
    boundaries.append(len(text))
    for end in boundaries:
        raw = text[start:end]
        left = len(raw) - len(raw.lstrip())
        right = len(raw.rstrip())
        if left < right:
            span_start = start + left
            span_end = start + right
            spans.append((text[span_start:span_end], span_start, span_end))
        start = end
    return spans


def _has_clause_verb(tokens: list[str]) -> bool:
    """Heuristically detect a finite verb in a short clause."""
    finite_verbs = _POLICY_VERBS | {
        "includes", "return", "cost", "pay", "take", "allow", "cover", "arrive",
        "issues", "processes", "provides", "accepts", "charges", "receives",
        "becomes", "remains", "applies", "ships", "refunds",
    }
    return any(token in _AUXILIARIES or token in finite_verbs for token in tokens)


def _is_independent_clause(text: str) -> bool:
    """Require enough words and a verb before splitting around 'and'."""
    tokens = [token for token in _normalize(text) if token not in _STOPWORDS]
    return len(tokens) >= 3 and _has_clause_verb(tokens)


def split_claims(answer: str) -> list[str]:
    """Split an answer conservatively into claim-like clauses."""
    claims: list[str] = []
    sentences = re.split(r"(?<=[.!?])\s+|[;\n]+", answer.strip())
    for sentence in sentences:
        pieces = re.split(r"\s+(?:but|however|moreover)\s+", sentence, flags=re.IGNORECASE)
        for piece in pieces:
            remaining = piece.strip()
            while remaining:
                split_at: tuple[int, int] | None = None
                for match in re.finditer(r"\s+and\s+", remaining, flags=re.IGNORECASE):
                    left = remaining[:match.start()].strip()
                    right = remaining[match.end():].strip()
                    if _is_independent_clause(left) and _is_independent_clause(right):
                        split_at = (match.start(), match.end())
                        break
                if split_at is None:
                    claims.append(remaining)
                    break
                left_end, right_start = split_at
                claims.append(remaining[:left_end].strip())
                remaining = remaining[right_start:].strip()
    return [claim for claim in claims if claim]


def _overlap(left: set[str], right: set[str]) -> float:
    """Measure the fraction of left-side content tokens found on the right."""
    return len(left & right) / len(left) if left else 0.0


def _polarity(text: str) -> bool:
    """Return whether a phrase contains one of the supported negation markers."""
    return any(token in _NEGATIONS for token in _normalize(text))


def _numbers(text: str) -> set[str]:
    """Extract normalized numeric values for constraint comparison."""
    return {token for token in _normalize(text) if re.fullmatch(r"\d+(?:\.\d+)?", token)}


def _contradiction(claim: str, reference_sentences: list[tuple[str, int, int]]) -> tuple[EvidenceSpan, str] | None:
    """Find explicit polarity, numeric, or omitted-condition conflicts."""
    claim_tokens = _content_tokens(claim)
    conditional = re.compile(r"\b(?:unless|except|only\s+if|provided\s+that)\b", re.IGNORECASE)
    for text, start, end in reference_sentences:
        ref_tokens = _content_tokens(text)
        ref_scope = ref_tokens - _numbers(text)
        claim_scope = claim_tokens - _numbers(claim)
        scope_coverage = _overlap(ref_scope, claim_scope)
        score = _overlap(claim_tokens, ref_tokens)
        polarity_conflict = _polarity(claim) != _polarity(text)
        reference_is_conditional = bool(conditional.search(text))
        claim_states_condition = bool(conditional.search(claim))
        if (
            reference_is_conditional
            and not claim_states_condition
            and polarity_conflict
            and score >= CONTRADICTION_THRESHOLD
        ):
            return EvidenceSpan(text, start, end, score), "Claim reverses a conditional rule and omits its stated exception."
        if scope_coverage < POLARITY_REFERENCE_COVERAGE:
            continue
        if polarity_conflict:
            return EvidenceSpan(text, start, end, score), "Claim polarity conflicts with this reference sentence."
        claim_numbers, ref_numbers = _numbers(claim), _numbers(text)
        if claim_numbers and ref_numbers and not claim_numbers.issubset(ref_numbers) and score >= CONTRADICTION_THRESHOLD:
            return EvidenceSpan(text, start, end, score), "Claim number conflicts with the matching reference sentence."
    return None


def check_grounding(
    reference_text: str,
    ai_answer: str,
    required_facts: list[str] | None = None,
    source_id: str | None = None,
    source_title: str | None = None,
    source_domain: str | None = None,
    source_trust: str | None = None,
) -> CheckResult:
    """Check answer claims and optionally attach source provenance metadata."""
    reference_sentences = _sentences(reference_text)
    reference_tokens = _content_tokens(reference_text)
    claim_results: list[ClaimResult] = []

    for claim in split_claims(ai_answer):
        claim_tokens = _content_tokens(claim)
        candidates: list[tuple[float, str, int, int]] = [
            (_overlap(claim_tokens, _content_tokens(text)), text, start, end)
            for text, start, end in reference_sentences
        ]
        best_score, best_text, best_start, best_end = max(candidates, default=(0.0, "", 0, 0), key=lambda item: item[0])
        best_evidence = EvidenceSpan(best_text, best_start, best_end, best_score) if best_text else None
        conflict = _contradiction(claim, reference_sentences)
        if conflict:
            evidence, reason = conflict
            verdict: Verdict = "CONTRADICTED"
            score = evidence.score
        elif best_score >= SUPPORT_THRESHOLD:
            verdict = "SUPPORTED"
            reason = "Most claim content tokens match this reference sentence; no checked conflict was found."
            score = best_score
        elif _overlap(claim_tokens, reference_tokens) < OFF_TOPIC_DOCUMENT_OVERLAP:
            verdict = "OFF_TOPIC"
            reason = "The claim has little meaningful token overlap with the reference document."
            score = _overlap(claim_tokens, reference_tokens)
        else:
            verdict = "UNSUPPORTED"
            reason = "The reference does not provide a strong lexical match for this claim."
            score = best_score
        evidence = conflict[0] if conflict else best_evidence
        claim_results.append(ClaimResult(claim, verdict, reason, evidence, score))

    fact_results: list[RequiredFactResult] = []
    for fact in required_facts or []:
        fact_tokens = _content_tokens(fact)
        matches = [( _overlap(fact_tokens, _content_tokens(result.claim)), result.claim) for result in claim_results]
        score, matched_claim = max(matches, default=(0.0, None), key=lambda item: item[0])
        fact_results.append(RequiredFactResult(fact, score >= SUPPORT_THRESHOLD, matched_claim if score >= SUPPORT_THRESHOLD else None, score))

    verdicts = {result.verdict for result in claim_results}
    if not claim_results or verdicts <= {"SUPPORTED"}:
        overall = "GROUNDED" if claim_results else "EMPTY_ANSWER"
    elif "CONTRADICTED" in verdicts or not (verdicts & {"SUPPORTED"}):
        overall = "NOT_GROUNDED"
    else:
        overall = "PARTIALLY_GROUNDED"
    present_facts = tuple(item.fact for item in fact_results if item.present)
    omitted_facts = tuple(item.fact for item in fact_results if not item.present)
    credibility_note = {
        "legacy_draft": "Warning: this answer relies on an unapproved legacy draft policy; verify against a current approved source before use.",
        "internal_guideline": "This source is an internal operational guideline, not a formal external policy.",
    }.get(source_trust)
    return CheckResult(
        tuple(claim_results), tuple(fact_results), present_facts, omitted_facts, overall,
        source_id, source_title, source_domain, source_trust, credibility_note,
    )


def check_answer(reference_text: str, ai_answer: str, required_facts: list[str] | None = None) -> CheckResult:
    """Backward-compatible alias for the core grounding check."""
    return check_grounding(reference_text, ai_answer, required_facts)


def result_to_dict(result: CheckResult) -> dict[str, object]:
    """Convert result dataclasses to a JSON-serializable dictionary."""
    return result.to_dict()





