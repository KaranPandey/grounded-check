## 2026-12-04T00:00:00Z — Core loader integration

- Added a Python-standard-library loader for policy and evaluation concepts, including frontmatter, body-section extraction, and cross-link validation.
- Connected the existing suite exports to the OKF concepts and preserved legacy e-commerce names for the CLI and API.
- Added source provenance fields and trust-aware credibility notes to checker results.
- Recorded the shipping-exception omission as a contradiction case so the deterministic checker can report the dropped condition explicitly.
# Bundle Audit Log

## 2026-12-04T00:00:00Z — Initial bundle creation

- Created the OKF v0.3 navigation index and audit log.
- Added five policy concepts covering retail support, cloud SLA, people operations, healthcare data privacy, and finance operations.
- Added ten linked evaluation concepts covering supported, partially supported, contradicted, off-topic, conditional-omission, internal-guideline, and legacy-draft credibility scenarios.
- Linked every evaluation case to its policy and every policy to its related cases.
- Marked the healthcare policy as a synthetic evaluation fixture and the travel policy as an unapproved legacy draft to prevent them being mistaken for current operational guidance.

## Trust interpretation

Trust labels describe the source's standing in this bundle; they are not claim verdicts. A claim may match text in a `legacy_draft` while still requiring independent credibility and currency review.

