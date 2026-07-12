"""Florida 'hire my first employee' rule set."""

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


def florida_first_hire_ruleset() -> "RuleSet":
    """Return the Florida first-employee RuleSet."""
    legal_version = LegalVersion(
        statutes="usc-2026-07-01",
        regulations="cfr-2026-07-01",
        guidance="agency-guidance-2026-07-01",
        decisions="court-feed-2026-07-01",
    )
    return (
        RuleSetBuilder(
            jurisdiction="FL", life_event="hiring_first_employee", legal_version=legal_version
        )
        .add_federal_base([federal_ein_rule(), federal_i9_rule()])
        .add_state_layer([_florida_new_hire_reporting_rule(), _florida_workers_comp_rule()])
        .build()
    )


def _florida_new_hire_reporting_rule() -> Rule:
    """Florida new hire reporting."""

    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        hire_date_value = facts.hire_date or facts.separation_date
        if hire_date_value is None:
            raise ValueError("hire_date or separation_date is required for first-hire rules")
        hire_date = datetime.combine(hire_date_value, datetime.min.time())
        deadline = hire_date + timedelta(days=20)
        return RuleOutput(
            category="Florida New Hire Reporting",
            answer="Florida employers must report new hires to the Florida New Hire Reporting Center within 20 days of hire.",
            next_actions=[
                NextAction(
                    description="Report the new hire to the Florida New Hire Reporting Center.",
                    deadline=deadline,
                    where="Florida New Hire Reporting Center",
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
                Source(citation="Fla. Stat. § 409.2576"),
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
        rule_id="florida-new-hire-reporting",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Florida New Hire Reporting",
        description="Florida employers must report new hires within 20 days.",
        sources=[
            Source(citation="42 U.S.C. § 653a"),
            Source(citation="Fla. Stat. § 409.2576"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="fl-new-hire@agency.gov",
        exceptions=[],
        dependencies=["federal-employer-definition"],
        applies=applies,
        apply=apply,
    )


def _florida_workers_comp_rule() -> Rule:
    """Florida workers' compensation guidance."""

    def applies(facts: FactPattern) -> bool:
        return facts.life_event == "hiring_first_employee"

    def apply(facts: FactPattern) -> RuleOutput:
        return RuleOutput(
            category="Florida Workers' Compensation",
            answer="Florida requires non-construction employers with four or more employees to carry workers' compensation insurance; construction employers with one or more employees must carry coverage.",
            next_actions=[
                NextAction(
                    description="Verify your industry and employee count, then obtain required workers' compensation coverage.",
                    where="Florida Division of Workers' Compensation",
                ),
            ],
            consequences=[
                Consequence(
                    description="Failure to carry required coverage can result in penalties and stop-work orders.",
                    severity="warning",
                ),
            ],
            sources=[
                Source(citation="Fla. Stat. § 440.10"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection"],
                conditions=["good_faith_disclosure"],
            ),
            confidence=0.90,
        )

    return Rule(
        rule_id="florida-workers-comp",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Florida Workers' Compensation",
        description="Florida workers' compensation requirements by industry and size.",
        sources=[Source(citation="Fla. Stat. § 440.10")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.90,
        maintainer="fl-dwc@agency.gov",
        exceptions=["construction-employer-threshold"],
        dependencies=["florida-employer-definition", "industry-classification"],
        applies=applies,
        apply=apply,
    )
