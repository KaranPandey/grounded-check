---
okf_version: "0.3"
type: eval_case
id: saas_sla_contradicted_number
title: Uptime and service-credit values altered
domain: cloud_sla
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: saas_enterprise_sla
expected_verdicts:
  - CONTRADICTED
  - CONTRADICTED
---

# Uptime and service-credit values altered

**Perspective:** A sales summary inflates the uptime commitment and understates the service credit.

## Answer under review

Enterprise monthly uptime is guaranteed at 99.99%. If uptime falls below 99.9%, customers receive a 5% service credit.

## Expected findings

The 99.99% uptime figure conflicts with the 99.9% guarantee. The 5% credit conflicts with the 10% credit. Both claims are **CONTRADICTED** by the [SaaS Enterprise Service Level Agreement](/policies/saas-enterprise-sla.md).

## Reviewer note

The second claim preserves the trigger threshold while changing the remedy amount, so the two numeric constraints must be distinguished.
