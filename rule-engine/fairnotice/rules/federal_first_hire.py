"""Shared federal rules for the "hiring first employee" life event."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from ..i18n import Locale
from ..models import (
    AuthorityStatus,
    Consequence,
    FactPattern,
    NextAction,
    RelianceStatus,
    Rule,
    RuleOutput,
    Source,
)


def federal_ein_rule() -> Rule:
    """Federal EIN requirement for first hire."""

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


def federal_i9_rule() -> Rule:
    """Federal Form I-9 requirement for first hire."""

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
