"""Ohio 'hire my first employee' rule set."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from ..models import (
    AuthorityStatus,
    Consequence,
    FactPattern,
    LegalVersion,
    NextAction,
    RelianceStatus,
    Rule,
    RuleOutput,
    Source,
)
from ..ruleset_builder import RuleSetBuilder
from .federal_first_hire import federal_ein_rule, federal_i9_rule


def ohio_first_hire_ruleset() -> "RuleSet":
    """Return the Ohio first-employee RuleSet."""
    legal_version = LegalVersion(
        statutes="usc-2026-07-01",
        regulations="cfr-2026-07-01",
        guidance="agency-guidance-2026-07-01",
        decisions="court-feed-2026-07-01",
    )
    return (
        RuleSetBuilder(
            jurisdiction="OH", life_event="hiring_first_employee", legal_version=legal_version
        )
        .add_federal_base([federal_ein_rule(), federal_i9_rule()])
        .add_state_layer([_ohio_new_hire_reporting_rule(), _ohio_workers_comp_rule()])
        .build()
    )


def _ohio_new_hire_reporting_rule() -> Rule:
    """Ohio new hire reporting to the Ohio Directory of New Hires."""

    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        hire_date_value = facts.hire_date or facts.separation_date
        if hire_date_value is None:
            raise ValueError("hire_date or separation_date is required for first-hire rules")
        hire_date = datetime.combine(hire_date_value, datetime.min.time())
        deadline = hire_date + timedelta(days=20)
        return RuleOutput(
            category="Ohio New Hire Reporting",
            answer="Ohio employers must report new hires to the Ohio Directory of New Hires within 20 days of hire.",
            next_actions=[
                NextAction(
                    description="Report the new hire to the Ohio Directory of New Hires.",
                    deadline=deadline,
                    where="Ohio Directory of New Hires",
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
                Source(citation="Ohio Rev. Code § 3121.89"),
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
        rule_id="ohio-new-hire-reporting",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Ohio New Hire Reporting",
        description="Ohio employers must report new hires within 20 days.",
        sources=[
            Source(citation="42 U.S.C. § 653a"),
            Source(citation="Ohio Rev. Code § 3121.89"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="ohio-new-hire@agency.gov",
        exceptions=[],
        dependencies=["federal-employer-definition"],
        applies=applies,
        apply=apply,
    )


def _ohio_workers_comp_rule() -> Rule:
    """Ohio workers' compensation requirement."""

    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        return RuleOutput(
            category="Ohio Workers' Compensation",
            answer="Ohio requires most employers with one or more employees to carry workers' compensation insurance.",
            next_actions=[
                NextAction(
                    description="Obtain Ohio workers' compensation coverage or apply for self-insurance authorization.",
                    where="Ohio Bureau of Workers' Compensation",
                ),
            ],
            consequences=[
                Consequence(
                    description="Failure to carry required coverage can result in penalties and liability.",
                    severity="critical",
                ),
            ],
            sources=[
                Source(citation="Ohio Rev. Code § 4123.35"),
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
        rule_id="ohio-workers-comp",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Ohio Workers' Compensation",
        description="Ohio employers generally must carry workers' compensation insurance.",
        sources=[Source(citation="Ohio Rev. Code § 4123.35")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="ohio-bwc@agency.gov",
        exceptions=[],
        dependencies=["ohio-employer-definition"],
        applies=applies,
        apply=apply,
    )
