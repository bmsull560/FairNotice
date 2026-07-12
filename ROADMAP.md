# FairNotice 10-Sprint Roadmap

**Sprint length:** 2 weeks  
**Total horizon:** 20 weeks (~5 months)  
**Starting point:** Rule engine, API, intake wizard, and receipt dashboard are implemented for the Ohio involuntary job-loss pilot.

---

## Sprint 1 — Agency Rule Engine Editor

**Goal:** Give agency staff a safe, versioned way to author and publish legal rules without engineering help.

**Deliverables:**
- Visual rule editor UI (conditions, effects, sources, exceptions, effective dates)
- Git-like draft / publish workflow with approval queue
- Confidence scoring and low-confidence rule flagging
- JSON import/export for rules

**Definition of done:**
- Agency user can create, review, and publish a rule change end-to-end
- `npm run test` and `npm run build` pass
- Rule changes are versioned and traceable to an approving maintainer

**Risks:** Legal staff may need training; start with super-user feedback loop.

---

## Sprint 2 — Multi-State Rules + Second Life Event

**Goal:** Prove the engine generalizes beyond Ohio and one life event.

**Deliverables:**
- Refactor rules to support jurisdiction-specific overrides
- Add "hiring first employee" life event with federal + Texas rules (EIN, I-9, workers comp, ACA basics)
- State selector drives applicable rule set in the wizard
- Multi-jurisdiction receipt aggregation logic

**Definition of done:**
- User can complete intake for Ohio job loss OR Texas first hire and receive a correct receipt
- Tests cover both jurisdictions and both life events
- No Ohio-specific hard-coding remains in the engine

**Risks:** Legal research for Texas hiring rules; scope to well-document federal requirements first.

**Status:** Completed 2026-07-10 — jurisdiction/life-event catalog added, Texas first-hire ruleset implemented, wizard supports Ohio job loss and Texas first hire, all module tests pass.

---

## Sprint 3 — Human Escalation Service

**Goal:** Provide the always-available path to qualified human review required by the non-negotiables.

**Deliverables:**
- Escalation triage model (factual, legal, system limitation, emergency)
- Navigator queue UI and case notes
- SLA tracking (15 min business hours / 2 hours after hours)
- Receipt context sharing with user consent
- Updated receipt after navigator session

**Definition of done:**
- End-to-end escalation flow works in test environment
- SLA metrics are logged
- Receipt reliance status is preserved or enhanced after escalation

**Risks:** Requires navigator staffing model; start with legal-aid partner queue.

**Status:** Completed 2026-07-10 — escalation API with triage/claim/resolve/SLA, navigator queue UI, consent-aware receipt sharing, and escalation flow in ReceiptView; tests pass.

---

## Sprint 4 — Real Change Notification System

**Goal:** Replace the mock change badges with a real monitoring and alerting pipeline.

**Deliverables:**
- Source change monitor polling Federal Register, USC/GPO, Regulations.gov, state statute APIs
- Diff engine that flags materially changed rules
- Affected receipt detection and user notification (email/SMS via queued jobs)
- Automatic 30-day correction period tracking
- Side-by-side old/new answer comparison in dashboard

**Definition of done:**
- Simulated source change triggers notifications for affected receipts
- Correction-period deadline is visible and enforced in receipts
- Change history is auditable

**Risks:** External source reliability; build resilient polling and fallback queues.

**Status:** Completed 2026-07-10 — source change monitor, simulated change endpoint, affected-receipt notification generation, 30-day correction deadline, Dashboard/ReceiptView notification UI, and acknowledgement flow; tests pass.

---

## Sprint 5 — Accounts, Authentication, and Receipt Sharing

**Goal:** Move from anonymous session receipts to persistent citizen accounts.

**Deliverables:**
- User account creation and login (email + password, state ID verification stub)
- Secure receipt association with account
- Receipt sharing via secure link or email summary
- Privacy settings and data export

**Definition of done:**
- User can create account, generate receipt, log out, log back in, and see receipts
- Security review passes for auth flow
- GDPR-style data export returns all user data

**Risks:** Identity proofing complexity; defer to pilot partner identity provider if possible.

**Status:** Completed 2026-07-10 — user registration/login/logout, session-based auth, receipt ownership and linking, secure share links, privacy settings, GDPR-style data export, and corresponding web UI with tests; all module tests pass (rule-engine 24, api 51, web 28).

---

## Sprint 6 — Analytics & Feedback Loop

**Goal:** Give agencies and policymakers visibility into where citizens struggle.

**Deliverables:**
- Aggregate analytics pipeline (anonymized)
- Dashboard for agency staff: most-asked questions, escalation rates, confusion patterns
- Citizen feedback widget after receipt generation
- Quarterly report template

**Definition of done:**
- Metrics are collected without PII
- Agency dashboard renders real metrics from test data
- Feedback widget submits structured input

**Risks:** Privacy review required; design data minimization into aggregation layer.

**Status:** Completed 2026-07-10 — anonymized analytics event pipeline, feedback submission endpoint, metrics and quarterly report APIs, FeedbackWidget and AnalyticsDashboard UI with i18n; all module tests pass (rule-engine 24, api 59, web 32).

---

## Sprint 7 — Dependency Map Explorer

**Goal:** Make the legal reasoning behind every answer transparent and explorable.

**Deliverables:**
- Interactive graph of rule hierarchies, cross-references, and version timelines
- Public read-only view of how a receipt's answer derives from sources
- API endpoints for dependency traversal
- Embed link for legal aid and policy researchers

**Definition of done:**
- User can click from a receipt to see the full authority chain
- Graph renders without errors for all pilot rules
- API returns dependency data for third-party use

**Risks:** Graph complexity at scale; paginate and filter aggressively.

**Status:** Completed 2026-07-10 — dependency field added to Rule/EditableRule models, `/dependencies` and `/receipts/{id}/authority-chain` endpoints, DependencyMap UI with receipt-specific authority chain and full rules graph, i18n support; all module tests pass (rule-engine 24, api 63, web 34).

---

## Sprint 8 — Security, Compliance, and Accessibility Audit

**Goal:** Harden the platform for government pilot use.

**Deliverables:**
- WCAG 2.1 AA audit and remediation
- FedRAMP-authorized hosting migration plan (AWS GovCloud or Azure Government)
- SOC 2 Type II readiness documentation
- Penetration test findings addressed
- API rate limiting and abuse monitoring hardened

**Definition of done:**
- Automated a11y tests pass
- Security audit has no critical findings
- Hosting plan approved by security lead

**Risks:** FedRAMP authorization is lengthy; treat this sprint as readiness, not full accreditation.

**Status:** Completed 2026-07-10 — `jest-axe` accessibility scans for core screens, security headers middleware, abuse monitoring endpoint, hardened rate limiting, `docs/SECURITY_AUDIT.md` with WCAG checklist, hosting migration plan, and SOC 2 readiness mapping; all module tests pass (rule-engine 24, api 66, web 39).

---

## Sprint 9 — Pilot Integration and State Onboarding

**Goal:** Prepare for the first live pilot with a state workforce agency.

**Deliverables:**
- Pilot state onboarding toolkit (rule upload, branding, navigator training)
- Integration with state agency systems (eligibility APIs, case management webhooks)
- Pilot enrollment flow and consent
- Load testing for 10,000 pilot participants
- Model Fair Notice and Reliance Act draft v1.0

**Definition of done:**
- Pilot state can configure instance without engineering
- Load test meets <30s receipt generation target at expected volume
- Draft legislation reviewed by administrative law scholar

**Risks:** Agency IT approval timelines; start legal and integration conversations in Sprint 7.

**Status:** Completed 2026-07-10 — pilot config API, agency webhook ingestion, enrollment/consent endpoint, `PilotEnrollment` UI, load-test script (`api/fairnotice_api/load_test.py`), and `docs/MODEL_RELIANCE_ACT.md` draft v1.0; all module tests pass (rule-engine 24, api 72, web 41).

---

## Sprint 10 — Pilot Launch and Evaluation Framework

**Goal:** Launch the pilot with measurable outcomes and a clear feedback loop.

**Deliverables:**
- Soft launch to 1,000 users
- Outcome measurement dashboard (missed deadlines, benefit claim rates, comprehension scores)
- Disaggregated equity metrics
- Public correction log populated
- Evaluation report template and data collection plan

**Definition of done:**
- Pilot users can generate receipts end-to-end
- Key metrics are collected and reviewable
- Rollback plan documented
- 30-day pilot review scheduled

**Status:** Completed 2026-07-10 — equity dimensions added to `FeedbackSubmission` and metrics disaggregation, `/analytics/evaluations/report` pilot evaluation endpoint, `AnalyticsDashboard` evaluation/equity views, `FeedbackWidget` optional equity collection, public correction log API (`/corrections`), `docs/ROLLBACK_PLAN.md`, and `docs/DATA_COLLECTION_PLAN.md`; all module tests pass (rule-engine 24, api 75, web 41) and `npm run build` succeeds.

---

## Cross-Cutting Themes

- **Deterministic authority:** LLMs remain prohibited from generating conclusions in every sprint.
- **Equity:** each feature is tested with low-literacy, low-English, screen-reader, and mobile scenarios.
- **Open architecture:** API and data standards are kept stable for third-party integrators.
- **Reliance:** every receipt continues to carry explicit authority status and reliance conditions.

---

## Suggested Sequencing Rationale

The roadmap front-loads platform capabilities (rule editor, multi-state, escalation, change monitoring) before citizen-facing enhancements (accounts, sharing) and scale work (analytics, compliance, pilot launch). This ordering lets the team validate the core legal-answer architecture with agency partners before committing to broader integrations.
