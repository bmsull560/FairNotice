# FairNotice Phase 3 Readiness Plan

**Version:** 1.0  
**Date:** July 2026  
**Status:** Draft — readiness framework for national rollout with 10+ life events

---

## 1. Purpose

This document defines the framework for expanding FairNotice from the Phase 2 pilot (3–5 states, 2 life events) to Phase 3 national coverage (all 50 states + D.C. + territories, 10+ life events). It specifies the repeatable process for adding life events, onboarding jurisdictions, and maintaining the non-negotiable requirements at scale.

---

## 2. National Expansion Principles

Before any new life event or jurisdiction enters production, it must satisfy the following non-negotiables:

1. **Deterministic authority** — Every answer traces through a reviewable rule path to identifiable legal authority.
2. **Traceable sources** — Every material conclusion links to a statute, regulation, guidance document, or decision.
3. **Authority separation** — Binding law, interpretation, guidance, and prediction are clearly distinguished.
4. **Reliance protection** — Every receipt carries explicit authority status, reliance conditions, and a challenge route.
5. **Equity disaggregation** — Outcome metrics are measured across demographic dimensions before launch.
6. **Open architecture** — API and data standards remain stable; breaking changes require 90-day notice.
7. **Human escalation** — An always-available path to qualified personnel exists for every event.
8. **Accessibility** — WCAG 2.1 AA minimum and multi-language support are required.

---

## 3. Life-Event Expansion Framework

### 3.1 Catalog of Candidate Events

| Category | Phase 3 Candidate Events | Current Status |
|----------|--------------------------|----------------|
| Employment | Involuntary job loss, hiring first employee, starting a business | Pilot/Phase 2 live |
| Family | Family/medical leave, adoption, domestic separation | Phase 3 candidate |
| Health | Disability diagnosis, Medicaid enrollment, Medicare enrollment | Phase 3 candidate |
| Housing | Eviction notice, foreclosure, rental assistance | Phase 3 candidate |
| Benefits | SNAP enrollment, unemployment claim, veterans benefits | Partial pilot coverage |

### 3.2 Event Onboarding Checklist

For each new life event, the implementation team must complete:

- [ ] Legal research memo identifying federal and state obligations.
- [ ] Rule authoring in the jurisdiction-inheritance model.
- [ ] Dependency map showing cross-references to existing rules.
- [ ] Wizard branching and intake question design.
- [ ] Plain-language answer templates in all supported languages.
- [ ] Receipt element audit (answer, facts, actions, consequences, sources, reliance, challenge route).
- [ ] Equity analysis plan and baseline metrics.
- [ ] Navigator escalation categories and training materials.
- [ ] Automated rule tests achieving >95% coverage of common fact patterns.
- [ ] User comprehension testing with target populations.
- [ ] Change-monitoring feeds for affected legal sources.

### 3.3 Web Component for Event Selection

The `LifeEventCatalog` component (`web/src/components/LifeEventCatalog.tsx`) provides the Phase 3 entry point. It groups events by category, shows availability status (`pilot`, `coming_soon`, `phase3`), and dispatches the selected event to the intake wizard. This component lets FairNotice advertise the full national roadmap while only enabling events that have completed the onboarding checklist.

---

## 4. State and Agency Onboarding Toolkit

### 4.1 Onboarding Phases

1. **Engagement** — Identify a willing state agency and sign a memorandum of understanding.
2. **Discovery** — Map the state's statutes, regulations, and agency systems relevant to prioritized life events.
3. **Ruleset Development** — Author state-specific rules using the federal base + state override pattern.
4. **Integration** — Connect state statute APIs, agency notification systems, and navigator networks.
5. **Pilot Launch** — Limited rollout with 1–2 life events and equity monitoring.
6. **Full Activation** — Expand to all agreed life events after meeting accuracy and equity targets.

### 4.2 Deliverables for Each State

- Signed participation agreement and data-sharing memorandum.
- Published ruleset with versioned sources and dependency map.
- Navigator network agreement and escalation SLA.
- Quarterly equity and outcome report template.
- Public correction log and change-notification procedures.

---

## 5. Governance and Maintenance Model

### 5.1 Governance Board

A multi-stakeholder board oversees Phase 3 expansion:

- **Federal agency representatives** — Ensure cross-state consistency and alignment with national policy.
- **State agency representatives** — Validate local rules and escalation pathways.
- **Legal aid and navigator organizations** — Represent user needs and equity concerns.
- **Technical maintainers** — Manage the rule engine, API standards, and security posture.
- **Independent audit panel** — Reviews accuracy, equity, and correction logs.

### 5.2 Change Control

- Rule changes follow a Git-like approval workflow before publication.
- Breaking API changes require 90-day notice and a migration guide.
- Material legal changes affecting active receipts trigger automatic 30-day correction periods.
- The public correction log records every error, correction, and remediation.

---

## 6. Success Metrics for Phase 3 Readiness

| Metric | Target | Measurement |
|--------|--------|-------------|
| Life events ready for soft launch | 3 new events | Onboarding checklist completion |
| States committed to launch | ≥1 additional state | Signed MOUs |
| Rule accuracy (independent audit) | >95% | Quarterly legal audit |
| User comprehension score | >80% | Post-receipt structured quiz |
| Receipt generation p99 latency | <30s | Load test at 10x pilot volume |
| Equity gap | None worse off | Disaggregated outcome comparison |

---

## 7. Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Legal complexity grows faster than rule-authoring capacity | Prioritize events with highest user impact; maintain human-in-the-loop for edge cases. |
| Inconsistent state implementations | Use federal base rules + documented override patterns; require cross-state review. |
| Navigator capacity constraints | Scale training modules and integrate referrals before expanding events. |
| Political or funding shifts | Build coalition support through the Summit on Fair Notice follow-on body. |

---

*This plan will be updated as each Phase 3 life event completes the onboarding checklist and as additional states commit to the FairNotice network.*
