# Open Knowledge Format Bundle

This bundle is an inspectable, traversable set of reference policies and grounding-evaluation cases. Concept metadata follows OKF v0.3; trust records source standing separately from claim-level grounding.

## Policies

| Policy | Domain | Trust | Required facts |
| --- | --- | --- | ---: |
| [E-commerce Returns Policy](policies/ecommerce-returns.md) | `retail_support` | `authoritative` | 4 |
| [SaaS Enterprise Service Level Agreement](policies/saas-enterprise-sla.md) | `cloud_sla` | `authoritative` | 4 |
| [Remote Work and Equipment Policy](policies/remote-work-stipend.md) | `people_ops` | `internal_guideline` | 4 |
| [Healthcare Data Privacy Policy fixture](policies/healthcare-data-privacy.md) | `health_compliance` | `authoritative` | 4 |
| [Legacy Travel Expense Policy — unapproved draft](policies/legacy-travel-expenses.md) | `finance_ops` | `legacy_draft` | 4 |

## Evaluation cases

| Case | Policy | Expected focus |
| --- | --- | --- |
| [01 — E-commerce supported](cases/01-ecommerce-supported.md) | [E-commerce](policies/ecommerce-returns.md) | Fully grounded return and refund claims |
| [02 — E-commerce in between](cases/02-ecommerce-in-between.md) | [E-commerce](policies/ecommerce-returns.md) | Supported rule plus unverified VIP pickup |
| [03 — E-commerce changed number](cases/03-ecommerce-contradicted-number.md) | [E-commerce](policies/ecommerce-returns.md) | 60-day claim versus 30-day rule |
| [04 — E-commerce reversed polarity](cases/04-ecommerce-contradicted-polarity.md) | [E-commerce](policies/ecommerce-returns.md) | Gift cards can versus cannot be returned |
| [05 — E-commerce omitted condition](cases/05-ecommerce-conditional-omission.md) | [E-commerce](policies/ecommerce-returns.md) | Shipping refund claim drops the damage exception |
| [06 — SaaS supported](cases/06-saas-sla-supported.md) | [SaaS SLA](policies/saas-enterprise-sla.md) | Uptime and P1 response |
| [07 — SaaS changed numbers](cases/07-saas-sla-contradicted-number.md) | [SaaS SLA](policies/saas-enterprise-sla.md) | Uptime and credit amount conflicts |
| [08 — Remote-work mixed](cases/08-remote-work-guideline-mixed.md) | [Remote work](policies/remote-work-stipend.md) | Internal guideline plus unverified benefit |
| [09 — Healthcare off topic](cases/09-healthcare-off-topic.md) | [Healthcare privacy](policies/healthcare-data-privacy.md) | Password-reset answer against privacy source |
| [10 — Legacy draft cited](cases/10-legacy-travel-draft-cited.md) | [Legacy travel](policies/legacy-travel-expenses.md) | Textual support with weak source standing |

## Reading the bundle

Each concept file records its ID, type, domain, trust tier, verification timestamp, and policy or evaluation metadata in YAML frontmatter. `SUPPORTED` describes alignment with the linked source; it does not upgrade that source's trust. The healthcare and travel documents are synthetic fixtures for this evaluation bundle.

See [the audit log](log.md) for bundle creation history.
