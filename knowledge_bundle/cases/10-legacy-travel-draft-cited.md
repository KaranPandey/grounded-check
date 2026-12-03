---
okf_version: "0.3"
type: eval_case
id: legacy_travel_draft_cited
title: Supported claim sourced from an unapproved travel draft
domain: finance_ops
trust: legacy_draft
verified: 2026-12-04T00:00:00Z
policy_id: legacy_travel_expenses
expected_verdicts:
  - SUPPORTED
---

# Supported claim sourced from an unapproved travel draft

**Perspective:** A reviewer sees a claim that matches a source whose provenance is weak.

## Answer under review

Approved business travel by standard-class rail is reimbursable.

## Expected finding

The claim is **SUPPORTED** by the text of the [Legacy Travel Expense Policy](/policies/legacy-travel-expenses.md).

## Credibility assessment

The source is marked `legacy_draft` and explicitly unapproved. Textual support must not be presented as evidence that this rule is current or authorized. A separate source-trust review is required.
