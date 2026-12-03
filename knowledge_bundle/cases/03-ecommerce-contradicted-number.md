---
okf_version: "0.3"
type: eval_case
id: ecommerce_contradicted_number
title: Return window changed from 30 to 60 days
domain: retail_support
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: ecommerce_returns
expected_verdicts:
  - CONTRADICTED
---

# Return window changed from 30 to 60 days

**Perspective:** A support reply confidently gives a more generous deadline than the policy allows.

## Answer under review

Unworn items in their original packaging may be returned within 60 days of delivery for a full refund.

## Expected finding

The 60-day deadline is **CONTRADICTED** by the 30-day window in the [E-commerce Returns Policy](/policies/ecommerce-returns.md).

## Reviewer note

The wording otherwise tracks the policy closely, making the altered number the material error.
