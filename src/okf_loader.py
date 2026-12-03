"""Load the repository's small, documented subset of OKF v0.3 Markdown."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

_OKF_VERSION = "0.3"
_TRUST_VALUES = {"authoritative", "internal_guideline", "legacy_draft"}
_FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---(?:\s*\n|$)", re.DOTALL)
_FIELD = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$")
_LIST_ITEM = re.compile(r"^\s+-\s+(.*)$")
_LINK = re.compile(r"\[[^\]]+\]\(([^)]+\.md)(?:#[^)]*)?\)")
_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")


@dataclass(frozen=True)
class OKFPolicy:
    """Parsed policy concept and its clean reference text."""

    okf_version: str
    id: str
    title: str
    domain: str
    trust: str
    verified: str
    required_facts: tuple[str, ...]
    reference_text: str
    body: str
    links: tuple[str, ...]
    path: Path


@dataclass(frozen=True)
class OKFEvalCase:
    """Parsed evaluation concept and the answer being judged."""

    okf_version: str
    id: str
    title: str
    domain: str
    trust: str
    verified: str
    policy_id: str
    expected_verdicts: tuple[str, ...]
    answer_text: str
    body: str
    links: tuple[str, ...]
    path: Path


@dataclass(frozen=True)
class OKFBundle:
    """Validated policies, cases, and Markdown links from one OKF bundle."""

    policies: dict[str, OKFPolicy]
    eval_cases: dict[str, OKFEvalCase]
    markdown_links: dict[str, tuple[str, ...]]
    root: Path


def _unquote(value: str) -> str:
    """Decode the simple quoted scalar forms used by this bundle."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        quote = value[0]
        value = value[1:-1]
        if quote == '"':
            value = value.replace('\\"', '"').replace("\\\\", "\\")
        else:
            value = value.replace("''", "'")
    return value


def _parse_frontmatter(path: Path, text: str) -> tuple[dict[str, str | list[str]], str]:
    """Parse scalar fields and simple dash lists from YAML frontmatter."""
    match = _FRONTMATTER.match(text)
    if not match:
        raise ValueError(f"{path}: missing or malformed YAML frontmatter")
    fields: dict[str, str | list[str]] = {}
    active_list: str | None = None
    for line in match.group(1).splitlines():
        item = _LIST_ITEM.match(line)
        if item and active_list:
            value = fields[active_list]
            if isinstance(value, list):
                value.append(_unquote(item.group(1)))
            continue
        field = _FIELD.match(line)
        if not field:
            if line.strip():
                raise ValueError(f"{path}: unsupported frontmatter line: {line!r}")
            continue
        key, raw_value = field.group(1), (field.group(2) or "").strip()
        if not raw_value:
            fields[key] = []
            active_list = key
        else:
            fields[key] = _unquote(raw_value)
            active_list = None
    return fields, text[match.end():]


def _required_scalar(path: Path, fields: dict[str, str | list[str]], key: str) -> str:
    """Read a required scalar frontmatter field."""
    value = fields.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: required scalar {key!r} is missing")
    return value


def _required_list(path: Path, fields: dict[str, str | list[str]], key: str) -> tuple[str, ...]:
    """Read a required list of non-empty scalar strings."""
    value = fields.get(key)
    if not isinstance(value, list) or any(not isinstance(item, str) or not item for item in value):
        raise ValueError(f"{path}: required list {key!r} is missing or malformed")
    return tuple(value)


def _validate_common(path: Path, fields: dict[str, str | list[str]], expected_type: str) -> tuple[str, str, str, str, str, str]:
    """Validate shared OKF fields and return version, ID, title, domain, trust, date."""
    version = _required_scalar(path, fields, "okf_version")
    kind = _required_scalar(path, fields, "type")
    if version != _OKF_VERSION:
        raise ValueError(f"{path}: expected OKF version {_OKF_VERSION!r}, got {version!r}")
    if kind != expected_type:
        raise ValueError(f"{path}: expected type {expected_type!r}, got {kind!r}")
    identifier = _required_scalar(path, fields, "id")
    title = _required_scalar(path, fields, "title")
    domain = _required_scalar(path, fields, "domain")
    trust = _required_scalar(path, fields, "trust")
    if trust not in _TRUST_VALUES:
        raise ValueError(f"{path}: unsupported trust tier {trust!r}")
    verified = _required_scalar(path, fields, "verified")
    if not _RFC3339.fullmatch(verified):
        raise ValueError(f"{path}: verified must be an RFC 3339 timestamp, got {verified!r}")
    return version, identifier, title, domain, trust, verified


def _section(body: str, headings: tuple[str, ...], path: Path) -> str:
    """Extract a level-two Markdown section by one of its heading names."""
    alternatives = "|".join(re.escape(heading) for heading in headings)
    pattern = re.compile(rf"^##\s+(?:{alternatives})\s*\n(.*?)(?=^##\s+|\Z)", re.IGNORECASE | re.MULTILINE | re.DOTALL)
    match = pattern.search(body)
    if not match:
        raise ValueError(f"{path}: expected Markdown section {headings!r} was not found")
    return "\n".join(line.rstrip() for line in match.group(1).strip().splitlines()).strip()


def _markdown_links(text: str) -> tuple[str, ...]:
    """Return Markdown links to .md files, ignoring optional fragment IDs."""
    return tuple(match.group(1).split("#", 1)[0] for match in _LINK.finditer(text))


def _load_policy(path: Path) -> OKFPolicy:
    """Load one policy concept file."""
    fields, body = _parse_frontmatter(path, path.read_text(encoding="utf-8-sig"))
    version, identifier, title, domain, trust, verified = _validate_common(path, fields, "policy")
    facts = _required_list(path, fields, "required_facts")
    reference = _section(body, ("Reference policy", "Draft policy text"), path)
    return OKFPolicy(version, identifier, title, domain, trust, verified, facts, reference, body.strip(), _markdown_links(body), path)


def _load_case(path: Path) -> OKFEvalCase:
    """Load one evaluation case concept file."""
    fields, body = _parse_frontmatter(path, path.read_text(encoding="utf-8-sig"))
    version, identifier, title, domain, trust, verified = _validate_common(path, fields, "eval_case")
    policy_id = _required_scalar(path, fields, "policy_id")
    verdicts = _required_list(path, fields, "expected_verdicts")
    answer = _section(body, ("Answer under review",), path)
    return OKFEvalCase(version, identifier, title, domain, trust, verified, policy_id, verdicts, answer, body.strip(), _markdown_links(body), path)


def _validate_links(root: Path, markdown_files: list[Path]) -> dict[str, tuple[str, ...]]:
    """Validate every Markdown file link in the bundle and record its targets."""
    link_map: dict[str, tuple[str, ...]] = {}
    for path in markdown_files:
        text = path.read_text(encoding="utf-8-sig")
        links = _markdown_links(text)
        resolved: list[str] = []
        for link in links:
            target = root / link.lstrip("/") if link.startswith("/") else path.parent / link
            if not target.resolve().is_file():
                raise ValueError(f"{path}: Markdown link {link!r} does not resolve to a file")
            resolved.append(str(target.resolve()))
        link_map[str(path.resolve())] = tuple(resolved)
    return link_map


def load_okf_bundle(bundle_dir: str | Path) -> OKFBundle:
    """Load and validate all OKF v0.3 policy and evaluation Markdown files."""
    root = Path(bundle_dir).resolve()
    policy_dir = root / "policies"
    case_dir = root / "cases"
    if not policy_dir.is_dir() or not case_dir.is_dir():
        raise ValueError(f"{root}: expected policies/ and cases/ directories")
    policy_paths = sorted(policy_dir.glob("*.md"))
    case_paths = sorted(case_dir.glob("*.md"))
    policies_list = [_load_policy(path) for path in policy_paths]
    cases_list = [_load_case(path) for path in case_paths]
    policies = {policy.id: policy for policy in policies_list}
    cases = {case.id: case for case in cases_list}
    if len(policies) != len(policies_list):
        raise ValueError(f"{root}: duplicate policy IDs")
    if len(cases) != len(cases_list):
        raise ValueError(f"{root}: duplicate evaluation case IDs")
    for case in cases_list:
        if case.policy_id not in policies:
            raise ValueError(f"{case.path}: unknown policy_id {case.policy_id!r}")
    markdown_files = sorted(root.rglob("*.md"))
    links = _validate_links(root, markdown_files)
    return OKFBundle(policies, cases, links, root)

