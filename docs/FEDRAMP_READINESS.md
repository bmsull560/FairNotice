# FedRAMP Readiness Assessment

**Version:** 1.0  
**Date:** July 2026  
**Target:** FedRAMP Moderate authorization for the FairNotice Open Legal-Answer API  
**Status:** In preparation — engineering controls implemented, authorization package in draft

---

## 1. Purpose

This document summarizes FairNotice's readiness to pursue a FedRAMP Moderate authorization. It maps the platform's current security controls to FedRAMP baseline requirements and identifies the remaining steps before an Authorization to Operate (ATO) can be granted.

---

## 2. System Boundary

| Component | Environment | Data processed |
|-----------|-------------|----------------|
| Web application (React + Vite) | FedRAMP-authorized cloud frontend | Citizen intake facts, receipt artifacts |
| API layer (FastAPI) | FedRAMP-authorized cloud backend | Receipts, rules, user sessions, audit logs |
| Rule engine (Python) | Same backend runtime | Legal rules, fact patterns, deterministic evaluations |
| PostgreSQL primary | FedRAMP-authorized managed database | Receipts, user accounts, source provenance |
| Redis cache | FedRAMP-authorized managed cache | Hot rulesets, rate-limit buckets, session state |
| External identity provider | Login.gov (planned production) | Authentication assertions, identity verification |

The authorization boundary includes all FairNotice-controlled components and their interactions with external government identity and legal-source services.

---

## 3. Control Families Summary

| Control Family | Status | Notes |
|----------------|--------|-------|
| Access Control (AC) | Partial | API-key and session-token authentication in place; Login.gov stub integrated; role-based access for navigators and caseworkers. |
| Audit and Accountability (AU) | Implemented | Every receipt generation, change notification, escalation, and API request is logged with timestamp, actor, and rule version. |
| Configuration Management (CM) | Implemented | Ruleset versioning, immutable receipt versions, and a public correction log provide configuration traceability. |
| Contingency Planning (CP) | In draft | Rollback plan documented; automated backups and disaster-recovery drills planned for Sprint 19. |
| Identification and Authentication (IA) | Partial | Local accounts supported; Login.gov-style federated identity stub added in Sprint 18. Production integration with Login.gov is pending agency partnership. |
| Incident Response (IR) | In draft | Abuse monitoring records policy violations; formal IR plan and SOC 2 Type II audit scheduled. |
| Maintenance (MA) | Planned | Maintenance windows and change-control procedures will be formalized before national launch. |
| Media Protection (MP) | N/A | No removable media in scope. |
| Physical and Environmental Protection (PE) | Inherited | Inherited from FedRAMP-authorized cloud provider (AWS GovCloud / Azure Government). |
| Planning (PL) | In draft | System Security Plan (SSP) draft in progress; contingency and incident-response plans linked. |
| Risk Assessment (RA) | In progress | Security audit completed; penetration test and vulnerability remediation scheduled. |
| System and Services Acquisition (SA) | Planned | Vendor management and supply-chain review will be completed before authorization. |
| System and Communications Protection (SC) | Implemented | End-to-end encryption in transit (TLS 1.3), security headers middleware, input validation, and rate limiting. |
| System and Information Integrity (SI) | Implemented | Deterministic rule engine, public correction log, change monitoring, and version immutability protect answer integrity. |

---

## 4. Key Engineering Controls

- **Deterministic authority source:** The rule engine — not an LLM — generates all legally operative conclusions. This satisfies integrity and accountability requirements.
- **Immutable receipts:** Every receipt references a fixed `legal_version` and is stored with an auditable creation timestamp.
- **Public correction log:** Errors are disclosed and corrected transparently.
- **Rate limiting and abuse monitoring:** Per-key rate limits and an abuse monitor protect API availability and integrity.
- **Security headers:** Content-Security-Policy, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, and Permissions-Policy are enforced on API responses.
- **Privacy minimization:** Only facts legally material to an answer are collected.

---

## 5. Remaining Authorization Tasks

1. Complete System Security Plan (SSP) and control implementations.
2. Integrate with production Login.gov OpenID Connect flow.
3. Complete SOC 2 Type II audit and annual penetration test.
4. Finalize contingency planning, incident response, and configuration management procedures.
5. Engage a FedRAMP Third-Party Assessment Organization (3PAO).
6. Submit authorization package to the sponsoring agency.

---

## 6. Acceptance Criteria

- Security audit has zero critical findings.
- Login.gov integration is validated in a staging environment.
- FedRAMP authorization package is submitted and in review.
- All Moderate baseline controls are implemented and evidenced.

---

## 7. Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| FedRAMP timeline extends beyond launch window | Begin package drafting and 3PAO engagement in Sprint 18; use phased ATO approach. |
| Agency sponsorship delayed | Maintain parallel state-level ATO pathway and leverage Summit coalition relationships. |
| Third-party dependency vulnerabilities | Maintain a software bill of materials (SBOM) and automated dependency scanning. |

---

*This document is a living artifact and will be updated as Sprint 18–20 security and identity work progresses.*
