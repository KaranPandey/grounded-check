---
okf_version: "0.3"
type: eval_case
id: healthcare_off_topic
title: Password-reset instructions against privacy policy
domain: health_compliance
trust: authoritative
verified: 2026-12-04T00:00:00Z
policy_id: healthcare_data_privacy
expected_verdicts:
  - OFF_TOPIC
---

# Password-reset instructions against privacy policy

**Perspective:** A response has drifted into account support rather than answering a privacy question.

## Answer under review

To reset your password, click Forgot Password and enter the verification code sent to your email.

## Expected finding

The instructions are **OFF_TOPIC** relative to the [Healthcare Data Privacy Policy](/policies/healthcare-data-privacy.md), which addresses access controls, encryption, audit logging, and disclosures.

## Reviewer note

The reference is a synthetic evaluation fixture, not a full HIPAA policy. The classification tests topical relevance only.
