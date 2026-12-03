---
okf_version: "0.3"
type: eval_case
id: ecommerce_conditional_omission
title: Shipping refund exception omitted
domain: retail_support
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: ecommerce_returns
expected_verdicts:
  - CONTRADICTED
---

# Shipping refund exception omitted

**Perspective:** A concise answer drops the qualifying exception and turns a conditional rule into a broad promise.

## Answer under review

Original shipping fees are refundable when a customer returns an item.

## Expected finding

Treat the blanket claim as **CONTRADICTED** because the policy's default that original shipping fees are non-refundable. The [E-commerce Returns Policy](/policies/ecommerce-returns.md) allows an exception only when the item arrived damaged or defective.

## Reviewer note

This case probes conditional scope. A lexical checker may flag the polarity flip but fail to reason correctly about the “unless” clause; the omitted condition is the core issue for human review.


