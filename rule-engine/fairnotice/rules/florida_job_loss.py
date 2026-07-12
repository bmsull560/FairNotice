"""Florida involuntary job loss ruleset demonstrating multi-state architecture.

This ruleset uses the RuleSetBuilder to layer federal base rules with a
Florida-specific COBRA override (mini-COBRA for smaller employers) and
Florida Reemployment Assistance rule.
"""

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
    Source,
)
from ..ruleset_builder import RuleSetBuilder


def florida_job_loss_ruleset() -> "RuleSet":
    """Return the Florida involuntary job loss RuleSet using layered architecture."""
    legal_version = LegalVersion(
        statutes="usc-2026-07-01",
        regulations="cfr-2026-07-01",
        guidance="agency-guidance-2026-07-01",
        decisions="court-feed-2026-07-01",
    )
    return (
        RuleSetBuilder(
            jurisdiction="FL", life_event="involuntary_job_loss", legal_version=legal_version
        )
        .add_federal_base([_federal_cobra_rule()])
        .add_state_layer(
            [_florida_mini_cobra_rule(), _florida_reemployment_assistance_rule()],
            overrides=["federal-cobra-base"],
        )
        .build()
    )


def _federal_cobra_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return (
            facts.current_health_coverage is True
            and facts.employer_size >= 20
            and facts.separation_type in ("involuntary", "voluntary", "reduction_hours")
        )

    def apply(facts: FactPattern) -> RuleOutput:
        locale = Locale(facts.language_preference)
        election_deadline = datetime.combine(
            facts.separation_date + timedelta(days=60), datetime.min.time()
        )
        return RuleOutput(
            category="COBRA Continuation Coverage",
            answer=locale.get("cobra.answer"),
            next_actions=[
                NextAction(
                    description=locale.get("cobra.next.elect"),
                    deadline=election_deadline,
                ),
            ],
            consequences=[
                Consequence(
                    description=locale.get("cobra.consequence.miss"),
                    severity="critical",
                ),
            ],
            sources=[
                Source(citation="29 U.S.C. § 1162"),
                Source(citation="26 C.F.R. § 54.4980B-6"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection", "correction_period_30d"],
                conditions=["good_faith_disclosure", "material_error"],
            ),
            confidence=0.98,
        )

    return Rule(
        rule_id="federal-cobra-base",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="COBRA Continuation Coverage",
        description="Federal COBRA continuation coverage for employers with 20+ employees.",
        sources=[Source(citation="29 U.S.C. § 1162")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.98,
        maintainer="dol-cobra-unit@agency.gov",
        applies=applies,
        apply=apply,
    )


def _florida_mini_cobra_rule() -> Rule:
    """Florida mini-COBRA: employers with 2-19 employees, 30-day election window."""

    def applies(facts: FactPattern) -> bool:
        return (
            facts.current_health_coverage is True
            and 2 <= facts.employer_size < 20
            and facts.separation_type in ("involuntary", "voluntary", "reduction_hours")
        )

    def apply(facts: FactPattern) -> RuleOutput:
        election_deadline = datetime.combine(
            facts.separation_date + timedelta(days=30), datetime.min.time()
        )
        return RuleOutput(
            category="COBRA Continuation Coverage",
            answer="Florida mini-COBRA gives you 30 days to elect continuation coverage.",
            next_actions=[
                NextAction(
                    description="Elect Florida mini-COBRA within 30 days of the qualifying event.",
                    deadline=election_deadline,
                    where="Florida Department of Financial Services",
                ),
            ],
            consequences=[
                Consequence(
                    description="If you miss the mini-COBRA election deadline, you forfeit continuation coverage.",
                    severity="critical",
                ),
            ],
            sources=[Source(citation="Fla. Stat. § 627.6692")],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection", "correction_period_30d"],
                conditions=["good_faith_disclosure", "material_error"],
            ),
            confidence=0.95,
        )

    return Rule(
        rule_id="florida-mini-cobra",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="COBRA Continuation Coverage",
        description="Florida mini-COBRA continuation coverage for employers with 2-19 employees.",
        sources=[Source(citation="Fla. Stat. § 627.6692")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="fl-dfs-mini-cobra@agency.gov",
        exceptions=[],
        dependencies=["florida-group-health-definition"],
        applies=applies,
        apply=apply,
    )


def _florida_reemployment_assistance_rule() -> Rule:
    """Florida Reemployment Assistance (unemployment insurance) filing rule."""

    def applies(facts: FactPattern) -> bool:
        return facts.separation_type == "involuntary"

    def apply(facts: FactPattern) -> RuleOutput:
        file_deadline = datetime.combine(
            facts.separation_date + timedelta(days=7), datetime.min.time()
        )
        return RuleOutput(
            category="Unemployment Insurance",
            answer="File for Florida Reemployment Assistance as soon as possible after your job ends.",
            next_actions=[
                NextAction(
                    description="File your initial Reemployment Assistance claim with Florida DEO.",
                    deadline=file_deadline,
                    where="Florida Department of Economic Opportunity (DEO)",
                ),
                NextAction(
                    description="Continue requesting benefit payments every two weeks while eligible.",
                ),
            ],
            consequences=[
                Consequence(
                    description="Waiting to file may reduce or delay your benefit payments.",
                    severity="warning",
                ),
            ],
            sources=[
                Source(citation="Fla. Stat. § 443.091"),
                Source(citation="Fla. Admin. Code Rule 73B-10.019"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(
                protected=True,
                remedies=["penalty_protection"],
                conditions=["good_faith_disclosure"],
            ),
            confidence=0.92,
        )

    return Rule(
        rule_id="florida-reemployment-assistance",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="Unemployment Insurance",
        description="Florida Reemployment Assistance filing requirements.",
        sources=[Source(citation="Fla. Stat. § 443.091")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.92,
        maintainer="fl-deo-ra-unit@agency.gov",
        exceptions=[],
        dependencies=["florida-wage-history", "able-and-available-requirement"],
        applies=applies,
        apply=apply,
    )
