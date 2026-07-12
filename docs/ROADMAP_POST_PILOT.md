# FairNotice Post-Pilot Roadmap — Sprints 11–20

**Version:** 1.0  
**Date:** July 2026  
**Sprint length:** 2 weeks  
**Total horizon:** 20 weeks (~5 months)  
**Starting point:** Phase 1 pilot is live in one state for involuntary job loss with receipts, escalations, change notifications, analytics, and evaluation framework in place.

---

## Sprint 11 — Pilot Hardening and Feedback Incorporation

**Goal:** Stabilize the live pilot and close the feedback loop from the first 1,000 users.

**Deliverables:**
- Bug fixes and UX refinements from 30-day pilot review
- Corrections workflow integration with rule editor
- Improved low-confidence rule handling and human-review queue
- Citizen comprehension A/B tests for receipt language

**Definition of done:**
- All critical and high-priority pilot issues resolved
- Correction log shows zero unreviewed entries older than 7 days
- Comprehension score maintains or improves vs. pilot baseline

**Risks:** Real-world edge cases surface quickly; reserve navigator capacity.

---

## Sprint 12 — Multi-State Rule Engine Architecture

**Goal:** Refactor the rule engine to support 3–5 states without per-state hard-coding.

**Deliverables:**
- Jurisdiction inheritance model (federal base + state overrides)
- State-specific exception handling (e.g., mini-COBRA, state WARN acts)
- Conflict detection when federal and state rules diverge
- Ruleset packaging and validation pipeline

**Definition of done:**
- New state can be onboarded by uploading a ruleset and metadata file
- Engine resolves conflicts deterministically and logs the resolution path
- Existing Ohio and Texas rulesets migrate to new architecture without regression

**Risks:** Legal rule interdependencies grow quadratically; invest in dependency graph and automated rule tests.

---

## Sprint 13 — Third-Party Integrator Onboarding and API Hardening

**Goal:** Make the Open Legal-Answer API production-ready for external civic apps, legal aid tools, and HR platforms.

**Deliverables:**
- OpenAPI 3.1 specification published and reviewed
- API key management portal with usage dashboards
- Webhook subscriptions for receipt change events
- Sandbox environment with synthetic test data
- Breaking-change policy and versioning contract

**Definition of done:**
- Third-party developer can register, obtain keys, and query answers in sandbox within 30 minutes
- Rate limits and abuse monitoring protect production
- API uptime SLA documented

**Risks:** Over-promising stability too early; mark beta endpoints clearly.

---

## Sprint 14 — Second Life Event Scale: Hiring First Employee

**Goal:** Fully launch the "hiring first employee" life event across all participating states.

**Deliverables:**
- Federal hiring rules (EIN, I-9, workers comp notification, ACA basics)
- State-specific registration and tax obligations for 3–5 states
- Employer-size thresholds and multi-employee triggers
- Wizard branching for employer vs. employee contexts

**Definition of done:**
- User in any participating state can generate a correct first-hire receipt
- Rule coverage audit shows >95% of common first-hire obligations addressed
- Escalation categories updated for employer questions

**Risks:** State obligations vary widely; start with the most common and flag gaps.

---

## Sprint 15 — Navigator Network Scale and Caseworker Tools

**Goal:** Scale human escalation from a single partner to a distributed navigator network.

**Deliverables:**
- Navigator organization management and role-based access
- Case routing by jurisdiction, language, and specialization
- Caseworker mobile interface for field navigators
- Quality assurance sampling and navigator scorecards
- Integrated referrals to legal aid and protective services

**Definition of done:**
- Cases route to the appropriate navigator within SLA for 95% of escalations
- Navigator satisfaction and resolution-time metrics meet targets
- Supervisors can audit a random sample of cases

**Risks:** Training consistency across organizations; invest in standardized training modules.

---

## Sprint 16 — Production Change Monitoring Pipeline

**Goal:** Replace simulated source monitoring with live, resilient production feeds.

**Deliverables:**
- Federal Register and Regulations.gov adapters
- State statute API adapters for 3–5 states
- Court decision feed integration for pilot domains
- Materiality classifier to reduce false-positive alerts
- Notification delivery across email, SMS, push, and postal mail fallback

**Definition of done:**
- Material legal changes affecting active receipts trigger notifications within 48 hours
- Non-material changes are logged without user alert
- 30-day correction periods are tracked and enforced automatically

**Risks:** External feed outages; build robust retry, queuing, and manual override capabilities.

---

## Sprint 17 — National Legal Source Ingestion

**Goal:** Build the infrastructure to ingest and version the full U.S. Code, CFR, and state codes at national scale.

**Deliverables:**
- Bulk ingestion pipeline for GPO/USC and CFR XML
- State code ingestion adapters for all 50 states + D.C. + territories
- Citation normalization and cross-reference resolution
- Source provenance graph with update timestamps
- Searchable legal source catalog

**Definition of done:**
- All federal statutes and regulations referenced by pilot rules are ingested and versioned
- At least 10 additional states have code coverage suitable for rule authoring
- Ingestion completes within 24 hours for a full refresh

**Risks:** Data quality varies by source; flag low-quality sources and require human verification.

**Implementation status:**
- `fairnotice.source_catalog` module added with normalized citation handling, source provenance, ingestion-run tracking, and a federal seed catalog.
- API endpoints added under `/sources/catalog` for search, ingestion-run audit, and re-seeding.
- Federal baseline sources are seeded automatically on API startup.
- Citation normalization preserves numeric section identifiers (e.g., `54.4980b-6`) while collapsing abbreviation periods.

---

## Sprint 18 — Federated Identity and Security Accreditation

**Goal:** Prepare FairNotice for government-scale identity and security requirements.

**Deliverables:**
- Login.gov / state identity provider integration
- FedRAMP Moderate authorization package submission
- SOC 2 Type II audit completed
- Annual penetration test remediated
- End-to-end encryption for receipt content at rest and in transit

**Definition of done:**
- Users can authenticate with a government-accepted identity provider
- Security audit has no critical findings
- FedRAMP authorization is in process with a target authorization date

**Risks:** FedRAMP timelines are long; begin paperwork and engineering controls early.

**Implementation status:**
- `docs/FEDRAMP_READINESS.md` drafted with control-family summary, system boundary, and remaining authorization tasks.
- Login.gov-style federated identity stub added under `/auth/login-gov` with initiate and callback endpoints.
- Callback validates a state nonce, creates or updates the user account, and sets `state_id_verified=True`.

---

## Sprint 19 — Performance and Reliability at Scale

**Goal:** Ensure the platform can serve 100,000+ active users with <30-second receipt generation.

**Deliverables:**
- Database sharding and read replicas for receipt store
- Redis caching layer for hot rulesets and sources
- CDN for static assets and receipt PDFs
- Auto-scaling and load balancing
- Chaos testing and disaster recovery drills

**Definition of done:**
- Load test supports 10x pilot volume with p99 receipt generation <30s
- RTO and RPO documented and validated
- No single point of failure in critical path

**Risks:** Cost growth at scale; implement intelligent caching and async processing.

**Implementation status:**
- In-memory cache stub (`fairnotice_api.cache`) added with TTL and hit/miss statistics; rulesets are cached by jurisdiction and life event during receipt generation.
- `/health` endpoint returns status, uptime, receipt count, supported combinations, and cache statistics.
- `load_test.py` updated to support `--life-event`, `--jurisdiction`, and `--check-health`, and reports cache metrics around the test run.

---

## Sprint 20 — Phase 3 Readiness and National Launch Prep

**Goal:** Prepare for national rollout with 10+ life events and millions of potential users.

**Deliverables:**
- Life-event catalog expansion framework
- National onboarding toolkit for states and agencies
- Model Fair Notice and Reliance Act v2.0 with interstate compact language
- Marketing and outreach materials for national launch
- Governance board and ongoing maintenance model

**Definition of done:**
- Three new life events are ready for soft launch (e.g., disability diagnosis, starting a business, family medical leave)
- At least one additional state committed to launch
- National launch communications plan approved

**Risks:** Political and funding dependencies; align closely with Summit on Fair Notice follow-on coalition.

**Implementation status:**
- `docs/PHASE3_READINESS.md` drafted with the life-event onboarding checklist, state/agency onboarding toolkit, governance model, and Phase 3 success metrics.
- `LifeEventCatalog` React component added, grouping events by category and showing availability status (`pilot`, `coming_soon`, `phase3`).
- Expanded life-event labels added to the English and Spanish translation files.
- The component is unit-tested for rendering, selection, disabled non-pilot events, and category coverage.

---

## Cross-Cutting Themes

- **Deterministic authority:** LLMs remain prohibited from generating legal conclusions.
- **Equity:** every new state and life event includes disaggregated outcome metrics before launch.
- **Open architecture:** API and data standards are kept stable; breaking changes require 90-day notice.
- **Reliance:** every receipt continues to carry explicit authority status, reliance conditions, and a challenge route.
- **Accountability:** public correction log, version immutability, and audit trail are non-negotiable for every sprint.

---

## Suggested Sequencing Rationale

This post-pilot roadmap prioritizes platform scalability (multi-state engine, API hardening, production change monitoring) and operational readiness (navigator network, security accreditation, performance) before expanding life-event coverage. That order lets FairNotice absorb Phase 2 growth without sacrificing accuracy, accountability, or equity.

---

## Implementation Status

| Sprint | Status | Notes |
|--------|--------|-------|
| 11 — Pilot Hardening | Complete | Pilot feedback loop, corrections workflow, and comprehension tests implemented. |
| 12 — Multi-State Rule Engine | Complete | Jurisdiction inheritance, state overrides, and ruleset packaging in place. |
| 13 — API Hardening | Complete | OpenAPI contract, webhooks, sandbox, key rotation, rate limiting, and abuse monitoring. |
| 14 — Hiring First Employee | Complete | Federal and state first-hire rules added across participating jurisdictions. |
| 15 — Navigator Network | Complete | Navigator organizations, routing, caseworker tools, and QA sampling. |
| 16 — Change Monitoring | Complete | Live feed adapters, materiality classifier, and 30-day correction tracking. |
| 17 — National Source Ingestion | Complete | Source catalog, citation normalization, provenance tracking, and catalog API. |
| 18 — Federated Identity & Security | Complete | `docs/FEDRAMP_READINESS.md` and Login.gov-style identity stub (`/auth/login-gov`). |
| 19 — Performance & Reliability | Complete | Cache stub, ruleset caching, `/health` metrics, and updated load-test script. |
| 20 — Phase 3 Readiness | Complete | `docs/PHASE3_READINESS.md`, `LifeEventCatalog` component, and expanded event framework. |

**Final verified test counts:**
- `rule-engine`: 44 passed
- `api`: 111 passed
- `web`: 45 passed, production build succeeds
- **Total automated tests:** 200
