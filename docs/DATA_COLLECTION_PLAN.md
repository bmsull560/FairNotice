# FairNotice Pilot Data Collection Plan

**Version:** 1.0  
**Date:** July 2026  
**Scope:** Phase 1 pilot (involuntary job loss, one participating state)

## 1. Purpose

This document describes what data the FairNotice pilot collects, why it is collected, how it is stored and protected, who can access it, and how long it is retained. The plan is designed to support pilot evaluation, equity auditing, and accountability while minimizing privacy risk.

## 2. Data Minimization Principle

FairNotice collects only facts and metadata that are legally material to generating an accurate receipt or evaluating the pilot. Personal identifiers are collected only when required for account services or navigator escalation, and are never used for analytics.

## 3. Data Categories

### 3.1 Receipt facts (material to the legal answer)

Collected during the structured intake wizard.

| Field | Purpose | Stored with receipt |
|-------|---------|---------------------|
| Jurisdiction | Determine applicable state and federal rules | Yes |
| Life event | Select ruleset | Yes |
| Separation date | Calculate deadlines | Yes |
| Employer size | Apply COBRA and WARN thresholds | Yes |
| Separation type | Determine program eligibility | Yes |
| Household size | Apply income-based programs | Yes |
| Monthly income | Apply income-based programs | Yes |
| Current health coverage | Determine COBRA applicability | Yes |
| Has 401(k) | Trigger retirement rollover guidance | Yes |
| Language preference | Translate receipt and route navigators | Yes |

### 3.2 Account data (optional)

Collected only when a user creates an account.

| Field | Purpose | Retention |
|-------|---------|-----------|
| Email address | Authentication, receipt access, notifications | Account lifetime + 90 days |
| Hashed password | Authentication | Account lifetime |
| Consent timestamp | Demonstrate informed consent | Account lifetime + 7 years |

### 3.3 Analytics data (anonymized)

Collected for pilot evaluation and improvement.

| Field | Purpose | PII? |
|-------|---------|------|
| Event type (e.g., receipt_generated) | Measure volume and flow | No |
| Jurisdiction / life event | Disaggregate usage | No |
| Timestamp | Measure timing and SLA | No |
| Feedback rating | Measure comprehension and satisfaction | No |
| Understanding indicator | Measure comprehension | No |
| Usefulness indicator | Measure utility | No |
| Confusion area | Identify improvement areas | No |
| Equity dimensions (optional) | Disaggregate outcomes by demographic group | No |

### 3.4 Escalation data

Collected when a user requests human navigator help.

| Field | Purpose | Retention |
|-------|---------|-----------|
| Receipt context | Enable navigator assistance | 90 days after case closure |
| User consent record | Demonstrate consent to share | 7 years |
| Case notes | Document resolution | 90 days after case closure |
| Outcome | Measure SLA and quality | 7 years (anonymized) |

### 3.5 Audit and correction data

Collected automatically for accountability.

| Field | Purpose | Retention |
|-------|---------|-----------|
| Receipt generation log | Prove what answer was given and when | 7 years |
| Rule version history | Trace answers to legal authority | 7 years |
| Correction log | Public record of errors and fixes | Permanent |
| Rate-limit and abuse events | Protect service integrity | 1 year |

## 4. Equity Dimensions

Users may optionally provide demographic information to support equity analysis. All equity fields are optional, free-text or selectable, and stored separately from identifiers. Supported dimensions:

- Language preference
- Literacy level
- Disability status
- Income bracket
- Geographic region (urban/suburban/rural)
- Race/ethnicity
- Age cohort
- Digital access level

Aggregate equity analysis is published in the pilot evaluation report. Individual responses are never disclosed.

## 5. Data Sources Outside FairNotice

The pilot evaluation may incorporate de-identified administrative data from participating agencies:

| Source | Data | Purpose |
|--------|------|---------|
| State workforce agency | Benefit claim rates, deadline compliance | Outcome evaluation |
| State tax authority | Penalty incidence | Outcome evaluation |
| State Medicaid/SNAP agency | Enrollment rates | Outcome evaluation |

Agency data is matched only at the aggregate or cohort level. Individual cross-walks require a separate data-use agreement.

## 6. Storage and Security

- All data is stored in a FedRAMP-authorized cloud environment.
- Data at rest is encrypted with AES-256.
- Data in transit uses TLS 1.3.
- Receipt facts are stored in PostgreSQL with row-level access controls.
- Account credentials are hashed with bcrypt.
- API keys and session tokens are rotated quarterly.

## 7. Access Controls

| Role | Access |
|------|--------|
| Citizen | Own receipts, own feedback, own account data |
| Navigator | Escalation cases they are assigned, with user consent |
| Agency caseworker | Aggregate metrics and rule maintenance data |
| System administrator | Infrastructure logs, no receipt content without legal process |
| Equity auditor | Anonymized aggregate data only |
| Legal counsel | Audit logs and correction records for compliance |

## 8. Retention and Deletion

| Data category | Retention | Deletion method |
|---------------|-----------|-----------------|
| Receipt facts | 7 years after expiration | Cryptographic erasure |
| Account data | Account lifetime + 90 days | Soft delete, then hard delete |
| Feedback (with equity dims) | 7 years | Hard delete |
| Escalation case data | 90 days after closure | Hard delete |
| Audit logs | 7 years | Immutable archive |
| Correction log | Permanent | Append-only |
| Analytics events | 7 years | Hard delete |

## 9. User Rights

Users may:

- View their receipts and account data
- Delete their account and associated receipts
- Withdraw feedback
- Request a copy of their data
- Correct material facts and regenerate a receipt

## 10. Anonymization and Research Use

Before any research or public reporting:

- Remove email addresses, names, and receipt IDs.
- Aggregate counts to a minimum cell size of 5 to prevent re-identification.
- Suppress small geographic or demographic cells.
- Publish only aggregate statistics and equity analysis.

## 11. Compliance

This plan supports compliance with:

- State and federal privacy laws applicable to the pilot jurisdiction
- FedRAMP security controls
- FairNotice non-negotiable product requirements
- Pilot participation terms signed by users

## 12. Review Schedule

This plan is reviewed:

- Before pilot launch
- After any material change to data collection
- Quarterly during the pilot
- After any privacy or security incident

---

*Questions about this plan should be directed to the FairNotice privacy officer and pilot product owner.*
