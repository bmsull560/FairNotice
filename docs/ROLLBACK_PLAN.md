# FairNotice Pilot Rollback Plan

**Version:** 1.0  
**Date:** July 2026  
**Scope:** Phase 1 pilot (involuntary job loss, one participating state)

## 1. Purpose

This document defines the conditions, procedures, and responsibilities for rolling back the FairNotice pilot if it creates harm, legal risk, or operational failure that cannot be corrected within the pilot's correction windows.

## 2. Triggers for Rollback

A rollback may be initiated when any of the following conditions are met:

- **Accuracy crisis:** A material legal answer is incorrect and affects more than 1% of active receipts, or any incorrect answer creates a binding harm (e.g., a missed deadline that cannot be cured).
- **Security or privacy incident:** Unauthorized access to receipt data, PII exposure, or evidence of data exfiltration.
- **Systemic inequity:** Disaggregated metrics show a protected group experiencing materially worse comprehension, escalation resolution, or outcome rates, and the cause cannot be remediated within 30 days.
- **Operational failure:** Receipt generation fails for more than 30 minutes during business hours, or change notifications are not delivered within SLA for more than 24 hours.
- **Legal or regulatory order:** A court, agency, or legislative body orders suspension of the pilot.
- **Agency withdrawal:** A participating agency formally withdraws and no replacement authority can assume responsibility for the affected rules.

## 3. Rollback Levels

| Level | Name | Description |
|-------|------|-------------|
| 1 | **Feature rollback** | Disable a specific rule, intake path, or feature while leaving the rest of the pilot operational. |
| 2 | **Life-event rollback** | Stop generating receipts for the involuntary-job-loss life event; preserve dashboard access for existing receipts. |
| 3 | **Full pilot suspension** | Halt all new receipt generation, escalation creation, and pilot enrollment; maintain read-only access to existing receipts and audit logs. |
| 4 | **Complete shutdown** | Terminate all services, archive data according to the data retention schedule, and notify stakeholders. |

## 4. Decision Authority

- **Level 1:** Pilot product owner, in consultation with the legal rule maintainer.
- **Level 2:** Pilot product owner, with notice to the participating state agency lead and FairNotice legal counsel.
- **Level 3:** FairNotice executive sponsor and participating state agency lead, jointly.
- **Level 4:** FairNotice executive sponsor, participating state agency lead, and legal counsel, jointly.

## 5. Rollback Procedure

1. **Assess.** Confirm the trigger, affected receipts, and likely harm. Preserve evidence in the audit log.
2. **Decide.** Invoke the appropriate rollback level based on the decision authority matrix.
3. **Notify.** Within 1 hour for Level 3+ and 4 hours for Level 1–2, notify:
   - Affected users (if any receipt is impacted)
   - Participating agencies
   - Navigator network
   - Legal aid partners
   - FairNotice leadership
4. **Execute.** Apply the technical rollback steps for the selected level.
5. **Monitor.** Confirm the rollback is effective and no new harmful receipts are generated.
6. **Report.** Within 72 hours, publish a public correction or incident summary to the public correction log.

## 6. Technical Rollback Steps

### Level 1 — Feature rollback

- Mark the affected rule as `suspended` in the rules admin API.
- Re-evaluate all active receipts that depended on the rule; issue updated receipts where the rule materially changed the answer.
- Record the suspension in the public correction log.

### Level 2 — Life-event rollback

- Disable the `/answers` endpoint for the affected life event.
- Display a maintenance message on the intake wizard for that life event.
- Continue change monitoring and human escalation for existing receipts.
- Notify all users with active receipts for the life event.

### Level 3 — Full pilot suspension

- Set the pilot status to `suspended` in the pilot configuration.
- Disable receipt generation and new pilot enrollment across all endpoints.
- Preserve read-only dashboard access, escalation tracking, and correction logs.
- Halt marketing and outreach.

### Level 4 — Complete shutdown

- Terminate all running services in the authorized cloud environment.
- Export receipt, audit, and correction data to encrypted long-term storage.
- Execute the data retention and destruction schedule in `DATA_COLLECTION_PLAN.md`.
- Publish final incident and closure notices.

## 7. Communication Templates

Pre-drafted templates are maintained in the pilot operations repository for:

- User-facing service interruption notice
- Agency partner incident briefing
- Navigator network alert
- Public correction log entry
- Media inquiry response

## 8. Post-Rollback Review

Within 14 days of any Level 2+ rollback, convene a review with:

- Product and engineering leads
- Legal rule maintainer
- Agency caseworker representative
- Navigator representative
- Equity auditor

The review must produce:

- Root-cause analysis
- Corrective actions
- Conditions for re-launch or permanent closure
- Updated risk register entries

## 9. Re-launch Criteria

Re-launch after a Level 2+ rollback requires:

- Root cause remediated and independently verified
- Updated tests and rule audits passing
- Equity analysis showing no disparate impact
- Agency partner sign-off
- Updated communication plan

---

*This plan is a living document. It must be reviewed and exercised at least once per quarter during the pilot.*
