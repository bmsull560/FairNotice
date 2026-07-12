"""Texas "hire my first employee" rule set for the FairNotice pilot."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from ..i18n import Locale
from ..models import (
    AuthorityStatus,
    Consequence,
    FactPattern,
    LegalVersion,
    NextAction,
    RelianceStatus,
    Rule,
    RuleOutput,
    RuleSet,
    Source,
)


def texas_first_hire_ruleset() -> RuleSet:
    """Return the Texas first-employee rule set."""
    return RuleSet(
        jurisdiction="TX",
        life_event="hiring_first_employee",
        legal_version=LegalVersion(
            statutes="usc-2026-07-01",
            regulations="cfr-2026-07-01",
            guidance="agency-guidance-2026-07-01",
            decisions="court-feed-2026-07-01",
        ),
        rules=[
            _ein_rule(),
            _i9_rule(),
            _texas_new_hire_reporting_rule(),
            _workers_comp_guidance(),
        ],
    )


def _ein_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        locale = Locale(facts.language_preference)
        return RuleOutput(
            category="Federal Employer Identification Number (EIN)",
            answer=locale.get(
                "ein.answer",
                "Apply for an EIN from the IRS before paying your first employee.",
            ),
            next_actions=[
                NextAction(
                    description="Apply for an EIN online at IRS.gov.",
                    where="Internal Revenue Service",
                    resource_url="https://www.irs.gov/businesses/small-businesses-self-employed/apply-for-an-employer-identification-number-ein-online",
                ),
            ],
            consequences=[
                Consequence(
                    description="You cannot file payroll tax returns without an EIN.",
                    severity="warning",
                ),
            ],
            sources=[
                Source(citation="26 U.S.C. § 6109"),
                Source(citation="26 C.F.R. § 301.6109-1"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection"],
                conditions=["good_faith_disclosure"],
            ),
            confidence=0.99,
        )

    return Rule(
        rule_id="federal-ein-first-hire",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Federal Employer Identification Number (EIN)",
        description="Employers must obtain an EIN before paying wages.",
        sources=[
            Source(citation="26 U.S.C. § 6109"),
            Source(citation="26 C.F.R. § 301.6109-1"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.99,
        maintainer="irs-employer-unit@agency.gov",
        exceptions=[],
        dependencies=["federal-employer-definition"],
        applies=applies,
        apply=apply,
    )


def _i9_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        hire_date_value = facts.hire_date or facts.separation_date
        if hire_date_value is None:
            raise ValueError("hire_date or separation_date is required for first-hire rules")
        hire_date = datetime.combine(hire_date_value, datetime.min.time())
        deadline = hire_date + timedelta(days=3)
        return RuleOutput(
            category="Form I-9 Employment Eligibility Verification",
            answer="You must complete Form I-9 for every employee within 3 business days of their start date.",
            next_actions=[
                NextAction(
                    description="Have the employee complete Section 1 of Form I-9 by their first day of work.",
                ),
                NextAction(
                    description="Review original documents and complete Section 2 within 3 business days.",
                    deadline=deadline,
                    where="USCIS Form I-9",
                ),
                NextAction(
                    description="Retain Form I-9 for at least 3 years after hire or 1 year after termination, whichever is later.",
                ),
            ],
            consequences=[
                Consequence(
                    description="Failure to complete or retain Form I-9 can result in civil penalties.",
                    severity="critical",
                ),
            ],
            sources=[
                Source(citation="8 U.S.C. § 1324a"),
                Source(citation="8 C.F.R. § 274a.2"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection"],
                conditions=["good_faith_disclosure"],
            ),
            confidence=0.99,
        )

    return Rule(
        rule_id="federal-i9-first-hire",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Form I-9 Employment Eligibility Verification",
        description="Employers must verify employment eligibility within 3 business days.",
        sources=[
            Source(citation="8 U.S.C. § 1324a"),
            Source(citation="8 C.F.R. § 274a.2"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.99,
        maintainer="uscis-i9-unit@agency.gov",
        exceptions=[],
        dependencies=["federal-employer-definition", "list-acceptable-documents"],
        applies=applies,
        apply=apply,
    )


def _texas_new_hire_reporting_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee" and facts.jurisdiction.upper() == "TX"

    def apply(facts: FactPattern) -> RuleOutput:
        hire_date_value = facts.hire_date or facts.separation_date
        if hire_date_value is None:
            raise ValueError("hire_date or separation_date is required for first-hire rules")
        hire_date = datetime.combine(hire_date_value, datetime.min.time())
        deadline = hire_date + timedelta(days=20)
        return RuleOutput(
            category="Texas New Hire Reporting",
            answer="Texas employers must report new hires to the Texas Attorney General's New Hire Reporting Center within 20 days of hire.",
            next_actions=[
                NextAction(
                    description="Report the new hire to the Texas New Hire Reporting Center.",
                    deadline=deadline,
                    where="Texas Attorney General New Hire Reporting Center",
                ),
            ],
            consequences=[
                Consequence(
                    description="Late reporting may result in penalties.",
                    severity="warning",
                ),
            ],
            sources=[
                Source(citation="42 U.S.C. § 653a"),
                Source(citation="Texas Family Code § 234.101"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection"],
                conditions=["good_faith_disclosure"],
            ),
            confidence=0.95,
        )

    return Rule(
        rule_id="texas-new-hire-reporting",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Texas New Hire Reporting",
        description="Texas employers must report new hires within 20 days.",
        sources=[
            Source(citation="42 U.S.C. § 653a"),
            Source(citation="Texas Family Code § 234.101"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="tx-ag-new-hire@agency.gov",
        exceptions=[],
        dependencies=["federal-employer-definition", "texas-private-employer-definition"],
        applies=applies,
        apply=apply,
    )


def _workers_comp_guidance() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee" and facts.jurisdiction.upper() == "TX"

    def apply(facts: FactPattern) -> RuleOutput:
        return RuleOutput(
            category="Texas Workers' Compensation",
            answer="Texas does not require most private employers to carry workers' compensation insurance, but it is strongly recommended to protect against liability.",
            next_actions=[
                NextAction(
                    description="Consider obtaining workers' compensation insurance or formally opting out with required notices.",
                    where="Texas Department of Insurance",
                ),
            ],
            consequences=[
                Consequence(
                    description="Without coverage, you may be liable for workplace injuries through negligence lawsuits.",
                    severity="warning",
                ),
            ],
            sources=[
                Source(citation="Texas Labor Code § 406.002"),
                Source(citation="Texas Department of Insurance Guidance"),
            ],
            authority_status=AuthorityStatus.AGENCY_GUIDANCE,
            reliance_status=RelianceStatus(
                protected=False,
                remedies=[],
                conditions=[],
            ),
            confidence=0.85,
        )

    return Rule(
        rule_id="texas-workers-comp-guidance",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Texas Workers' Compensation",
        description="Texas does not mandate workers' compensation for most private employers.",
        sources=[
            Source(citation="Texas Labor Code § 406.002"),
        ],
        authority_status=AuthorityStatus.AGENCY_GUIDANCE,
        confidence=0.85,
        maintainer="tdi-workers-comp@agency.gov",
        exceptions=[],
        dependencies=["texas-private-employer-definition", "common-law-employment-test"],
        applies=applies,
        apply=apply,
    )
