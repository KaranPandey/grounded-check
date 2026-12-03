---
okf_version: "0.3"
type: policy
id: saas_enterprise_sla
title: SaaS Enterprise Service Level Agreement
domain: cloud_sla
trust: authoritative
verified: 2026-12-04T00:00:00Z
required_facts:
  - "Enterprise customers are guaranteed 99.9% monthly uptime."
  - "P1 critical incidents receive a response within 15 minutes."
  - "If monthly uptime falls below 99.9%, Enterprise customers receive a 10% service credit."
  - "After cancellation, customers may export their data for 30 days."
---

# SaaS Enterprise Service Level Agreement

## Reference policy

Enterprise customers are guaranteed 99.9% monthly uptime. For a P1 critical incident, our response time is 15 minutes. If monthly uptime falls below 99.9%, Enterprise customers receive a 10% service credit. After cancellation, customers may export their data for 30 days.

## Evaluation cases

- [Supported uptime and incident-response claims](/cases/06-saas-sla-supported.md)
- [Contradicted uptime and credit values](/cases/07-saas-sla-contradicted-number.md)

