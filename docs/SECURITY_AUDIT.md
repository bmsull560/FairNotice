# FairNotice Security, Compliance, and Accessibility Audit

## Sprint 8 Status

This document captures the security, compliance, and accessibility posture of the FairNotice pilot platform as of Sprint 8.

---

## 1. Web Accessibility (WCAG 2.1 AA)

### Automated testing
- Added `jest-axe` to the web test suite.
- Accessibility scans run against core user flows:
  - `AuthForm`
  - `Dashboard`
  - `ReceiptView`
  - `FeedbackWidget`
  - `Wizard`
- All automated scans pass.

### Manual checks required before pilot launch
- [ ] Keyboard-only navigation end-to-end (intake → receipt → escalation)
- [ ] Screen-reader announcement of receipt status and deadlines
- [ ] Color-contrast verification of all status badges
- [ ] Focus management in the wizard step transitions
- [ ] Reduced-motion support for any future animations

### Known gaps
- The Rule Editor test emits a React `act(...)` warning; it is not an a11y failure but should be cleaned up.
- Custom rating buttons in `FeedbackWidget` use `<button>` elements and are keyboard accessible; confirm screen-reader state announcement.

---

## 2. API Security

### Headers
`SecurityHeadersMiddleware` adds the following response headers to every API response:

- `Content-Security-Policy`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy`

### Rate limiting and abuse monitoring
- Per-API-key sliding-window rate limiting is enforced (`/fairnotice_api/rate_limit.py`).
- Rate-limit violations are recorded in `AbuseMonitor`.
- `GET /admin/security/abuse-summary` returns blocked keys and violation counts.
- Auto-block threshold: more than 10 violations per key.

### Authentication
- API-key authentication on all public endpoints (`X-API-Key`).
- Session-token authentication for citizen account endpoints (`X-Session-Token`).
- Passwords hashed with `bcrypt`.

### Penetration-test checklist
- [ ] OWASP Top 10 review (injection, broken access control, etc.)
- [ ] Dependency vulnerability scan (`pip-audit`, `npm audit`)
- [ ] CORS configuration review before production
- [ ] Secrets rotation policy (API keys, session signing)
- [ ] Log redaction of PII and session tokens

---

## 3. Hosting Migration Plan

### Target environments
- **Production:** FedRAMP-authorized cloud
  - Primary: AWS GovCloud (US)
  - Alternative: Microsoft Azure Government

### Migration steps
1. **Account and landing zone**
   - Establish GovCloud account with agency sponsor.
   - Deploy isolated VPC with private subnets for API, database, and cache.
2. **Data residency**
   - All citizen data and receipt storage remains within US boundaries.
   - Database encryption at rest (AES-256) and in transit (TLS 1.3).
3. **Network controls**
   - WAF rules for common attack patterns.
   - DDoS protection via cloud-native shield service.
   - API Gateway with throttling aligned to rate-limit policy.
4. **Identity and access**
   - Integrate pilot-state identity provider for state-ID verification.
   - MFA for agency staff and navigators.
5. **Monitoring**
   - Centralized logging and alerting.
   - SIEM integration for abuse summary events.
6. **Disaster recovery**
   - Daily encrypted backups.
   - Documented runbook for failover to alternate region.

### Approval gate
- Security lead review and sign-off before production deployment.

---

## 4. SOC 2 Type II Readiness

### Trust Services Criteria mapping

| Criteria | Implementation | Evidence |
|---|---|---|
| Security | API keys, bcrypt password hashing, security headers, rate limiting | `test_security.py`, middleware code |
| Availability | Health checks, rate limiting, backup plan | hosting plan above |
| Processing integrity | Deterministic rule engine, receipt versioning, audit logs | rule-engine tests, receipt model |
| Confidentiality | Encryption in transit and at rest (target), minimal PII collection | privacy settings, data export |
| Privacy | GDPR-style export, privacy settings, data minimization | `users.py` export endpoint |

### Policies required before audit
- [ ] Information Security Policy
- [ ] Access Control Policy
- [ ] Incident Response Plan
- [ ] Risk Assessment Procedure
- [ ] Vendor Management Policy
- [ ] Data Retention and Disposal Policy

### Controls evidence
- [ ] User access review logs
- [ ] Change management records (rule editor versions)
- [ ] Vulnerability scan reports
- [ ] Backup and restoration test results
- [ ] Security awareness training records

---

## 5. Definition of Done for Sprint 8

- [x] Automated a11y tests pass for core screens.
- [x] Security headers are present on every API response.
- [x] Abuse monitoring endpoint is available and tested.
- [x] Hosting migration plan drafted.
- [x] SOC 2 readiness checklist created.

### Remaining before pilot
- [ ] Manual a11y audit with assistive technology.
- [ ] Penetration test with no critical findings.
- [ ] Security lead approval of hosting plan.
