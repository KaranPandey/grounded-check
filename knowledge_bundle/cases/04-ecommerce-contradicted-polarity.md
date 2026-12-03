---
okf_version: "0.3"
type: eval_case
id: ecommerce_contradicted_polarity
title: Gift-card returnability reversed
domain: retail_support
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: ecommerce_returns
expected_verdicts:
  - CONTRADICTED
---

# Gift-card returnability reversed

**Perspective:** A customer asks for confirmation before purchasing a digital gift card.

## Answer under review

Digital gift cards can be returned within 30 days of delivery for a full refund.

## Expected finding

The returnability claim is **CONTRADICTED** by the explicit prohibition in the [E-commerce Returns Policy](/policies/ecommerce-returns.md).

## Reviewer note

The answer reverses a direct policy rule. Its extra deadline and refund language are also unsupported.
