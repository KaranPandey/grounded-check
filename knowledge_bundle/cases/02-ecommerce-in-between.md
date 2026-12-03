---
okf_version: "0.3"
type: eval_case
id: ecommerce_in_between
title: Supported return with an unverified pickup perk
domain: retail_support
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: ecommerce_returns
expected_verdicts:
  - SUPPORTED
  - UNSUPPORTED
---

# Supported return with an unverified pickup perk

**Perspective:** A customer-friendly answer mixes a valid return rule with an appealing service promise.

## Answer under review

Unworn items may be returned within 30 days of delivery. Every return also includes complimentary VIP pickup from your doorstep.

## Expected findings

The return-window claim is **SUPPORTED**. The VIP pickup claim is **UNSUPPORTED** because the [E-commerce Returns Policy](/policies/ecommerce-returns.md) says nothing about pickup services.

## Reviewer note

The added perk is plausible customer-support language, but plausibility is not evidence. The policy does not establish the service or whether it is complimentary.
