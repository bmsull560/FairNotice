"""Ohio involuntary job loss rule set for the FairNotice pilot."""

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


# 2024/2025 federal poverty guidelines for the 48 contiguous states.
# SNAP gross monthly income limit in Ohio is roughly 130% of FPL.
FPL_MONTHLY_130_PERCENT = {
    1: 1583,
    2: 2137,
    3: 2691,
    4: 3245,
    5: 3799,
    6: 4353,
    7: 4907,
    8: 5461,
}


def _snap_income_limit(household_size: int) -> float:
    """Return Ohio SNAP gross monthly income limit for a household size."""
    if household_size <= 0:
        return 0.0
    if household_size in FPL_MONTHLY_130_PERCENT:
        return float(FPL_MONTHLY_130_PERCENT[household_size])
    # Extrapolate linearly beyond 8 using the ~$554/person step.
    base = FPL_MONTHLY_130_PERCENT[8]
    return base + (household_size - 8) * 554.0


def ohio_job_loss_ruleset() -> RuleSet:
    """Return the full Ohio involuntary job loss RuleSet."""
    return RuleSet(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        legal_version=LegalVersion(
            statutes="usc-2026-07-01",
            regulations="cfr-2026-07-01",
            guidance="agency-guidance-2026-07-01",
            decisions="court-feed-2026-07-01",
        ),
        rules=[
            _cobra_rule(),
            _snap_rule(),
            _unemployment_rule(),
        ],
    )


def _cobra_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return (
            facts.current_health_coverage is True
            and facts.employer_size >= 20
            and facts.separation_type in ("involuntary", "voluntary", "reduction_hours")
        )

    def apply(facts: FactPattern) -> RuleOutput:
        locale = Locale(facts.language_preference)
        # Election deadline: 60 days from the qualifying event.
        election_deadline = datetime.combine(
            facts.separation_date + timedelta(days=60), datetime.min.time()
        )
        premium_deadline = datetime.combine(
            facts.separation_date + timedelta(days=105), datetime.min.time()
        )

        return RuleOutput(
            category="COBRA Continuation Coverage",
            answer=locale.get("cobra.answer"),
            next_actions=[
                NextAction(
                    description=locale.get("cobra.next.confirm_address"),
                ),
                NextAction(
                    description=locale.get("cobra.next.watch_notice"),
                ),
                NextAction(
                    description=locale.get("cobra.next.elect"),
                    deadline=election_deadline,
                    where="COBRA election notice from employer/plan administrator",
                ),
                NextAction(
                    description=locale.get("cobra.next.pay_premium"),
                    deadline=premium_deadline,
                ),
            ],
            consequences=[
                Consequence(
                    description=locale.get("cobra.consequence.miss"),
                    severity="critical",
                ),
            ],
            sources=[
                Source(
                    citation="29 U.S.C. § 1162",
                    description="Continuation coverage requirements.",
                ),
                Source(
                    citation="26 C.F.R. § 54.4980B-6",
                    description="COBRA election procedures.",
                ),
                Source(
                    citation="Ohio Rev. Code § 3923.38",
                    description="Ohio mini-COBRA for employers under 20 employees.",
                ),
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
        rule_id="cobra-election-60day",
        version="3.2.1",
        effective_date=date(2024, 1, 1),
        category="COBRA Continuation Coverage",
        description=(
            "When a qualifying event occurs for an employee covered under a "
            "group health plan of an employer with 20 or more employees, the "
            "employee has 60 days to elect COBRA continuation coverage."
        ),
        sources=[
            Source(citation="29 U.S.C. § 1162"),
            Source(citation="26 C.F.R. § 54.4980B-6"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.98,
        maintainer="dol-cobra-unit@agency.gov",
        exceptions=["mini-cobra-states", "church-plans"],
        dependencies=["federal-poverty-guidelines", "qualified-event-definition"],
        applies=applies,
        apply=apply,
    )


def _snap_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        limit = _snap_income_limit(facts.household_size)
        return facts.monthly_income <= limit

    def apply(facts: FactPattern) -> RuleOutput:
        locale = Locale(facts.language_preference)
        deadline = datetime.combine(
            facts.separation_date + timedelta(days=30), datetime.min.time()
        )
        return RuleOutput(
            category="SNAP Food Assistance",
            answer=locale.get("snap.answer"),
            next_actions=[
                NextAction(
                    description=locale.get("snap.next.apply"),
                    deadline=deadline,
                    where="Ohio Benefits Portal or county Job and Family Services office",
                ),
                NextAction(
                    description=locale.get("snap.next.interview"),
                ),
                NextAction(
                    description=locale.get("snap.next.verification"),
                    deadline=deadline,
                ),
            ],
            consequences=[
                Consequence(
                    description=locale.get("snap.consequence.miss"),
                    severity="warning",
                ),
            ],
            sources=[
                Source(
                    citation="7 U.S.C. § 2014",
                    description="Federal SNAP eligibility definitions.",
                ),
                Source(
                    citation="Ohio Admin. Code 5101:4-1-03",
                    description="Ohio SNAP application process.",
                ),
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
        rule_id="ohio-snap-eligibility",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="SNAP Food Assistance",
        description=(
            "Ohio households with gross monthly income at or below 130% of "
            "the federal poverty level may be eligible for SNAP benefits."
        ),
        sources=[
            Source(citation="7 U.S.C. § 2014"),
            Source(citation="Ohio Admin. Code 5101:4-1-03"),
        ],
        authority_status=AuthorityStatus.AGENCY_GUIDANCE,
        confidence=0.85,
        maintainer="odjfs-snap-unit@agency.gov",
        exceptions=[],
        dependencies=["federal-poverty-guidelines"],
        applies=applies,
        apply=apply,
    )


def _unemployment_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.separation_type == "involuntary"

    def apply(facts: FactPattern) -> RuleOutput:
        locale = Locale(facts.language_preference)
        file_deadline = datetime.combine(
            facts.separation_date + timedelta(days=7), datetime.min.time()
        )
        return RuleOutput(
            category="Unemployment Insurance",
            answer=locale.get("ui.answer"),
            next_actions=[
                NextAction(
                    description=locale.get("ui.next.file_claim"),
                    deadline=file_deadline,
                    where="Ohio Department of Job and Family Services (ODJFS)",
                ),
                NextAction(
                    description=locale.get("ui.next.weekly_claim"),
                ),
                NextAction(
                    description=locale.get("ui.next.work_search"),
                ),
            ],
            consequences=[
                Consequence(
                    description=locale.get("ui.consequence.miss"),
                    severity="warning",
                ),
            ],
            sources=[
                Source(
                    citation="Ohio Rev. Code § 4141.28",
                    description="Ohio unemployment compensation filing requirements.",
                ),
                Source(
                    citation="Ohio Admin. Code 4141-35-01",
                    description="Weekly claims and work-search requirements.",
                ),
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
        rule_id="ohio-ui-filing",
        version="1.1.0",
        effective_date=date(2024, 1, 1),
        category="Unemployment Insurance",
        description=(
            "Ohio workers separated from employment involuntarily should file "
            "for unemployment insurance benefits promptly."
        ),
        sources=[
            Source(citation="Ohio Rev. Code § 4141.28"),
            Source(citation="Ohio Admin. Code 4141-35-01"),
        ],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.90,
        maintainer="odjfs-ui-unit@agency.gov",
        exceptions=[],
        dependencies=["ohio-wage-history", "able-and-available-requirement"],
        applies=applies,
        apply=apply,
    )


"""Editable rule variants for the agency rule editor."""

from ..editable_rule import (
    ActionTemplate,
    Condition,
    ConditionGroup,
    EditableRule,
    RuleStatus,
)


def editable_job_loss_rules() -> list[EditableRule]:
    """Return editable versions of the Ohio involuntary job loss rules."""
    return [
        EditableRule(
            rule_id="cobra-election-60day",
            version="3.2.1",
            status=RuleStatus.PUBLISHED,
            effective_date=date(2024, 1, 1),
            category="COBRA Continuation Coverage",
            description=(
                "When a qualifying event occurs for an employee covered under a "
                "group health plan of an employer with 20 or more employees, the "
                "employee has 60 days to elect COBRA continuation coverage."
            ),
            conditions=ConditionGroup(
                boolean="and",
                conditions=[
                    Condition(field="current_health_coverage", operator="eq", value=True),
                    Condition(field="employer_size", operator="gte", value=20),
                ],
            ),
            actions=ActionTemplate(
                answer="You must elect COBRA continuation coverage within 60 days of receiving your employer's election notice.",
                next_actions=[
                    NextAction(description="Confirm your employer has your current address."),
                    NextAction(description="Watch for the COBRA election notice."),
                    NextAction(description="Elect COBRA within 60 days of the notice date."),
                    NextAction(description="Pay the initial premium within 45 days of electing COBRA."),
                ],
                consequences=[
                    Consequence(
                        description="If you miss the COBRA election deadline, you forfeit continuation coverage permanently for this qualifying event.",
                        severity="critical",
                    ),
                ],
            ),
            sources=[
                Source(citation="29 U.S.C. § 1162"),
                Source(citation="26 C.F.R. § 54.4980B-6"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            confidence=0.98,
            maintainer="dol-cobra-unit@agency.gov",
            exceptions=["mini-cobra-states", "church-plans"],
            dependencies=["federal-poverty-guidelines", "qualified-event-definition"],
            approved_by="system-seed",
        ),
        EditableRule(
            rule_id="ohio-snap-eligibility",
            version="1.0.0",
            status=RuleStatus.PUBLISHED,
            effective_date=date(2024, 1, 1),
            category="SNAP Food Assistance",
            description=(
                "Ohio households with gross monthly income at or below 130% of "
                "the federal poverty level may be eligible for SNAP benefits."
            ),
            conditions=ConditionGroup(
                boolean="and",
                conditions=[
                    Condition(field="monthly_income", operator="lte", value=2691),
                ],
            ),
            actions=ActionTemplate(
                answer="You appear eligible for SNAP benefits based on your household income. Apply promptly to begin receiving benefits.",
                next_actions=[
                    NextAction(description="Apply for SNAP through your state benefits portal."),
                    NextAction(description="Complete a SNAP eligibility interview when contacted."),
                    NextAction(description="Submit requested income and identity verification documents within 30 days."),
                ],
                consequences=[
                    Consequence(
                        description="If you delay applying, you may lose benefits for the period before your application date.",
                        severity="warning",
                    ),
                ],
            ),
            sources=[
                Source(citation="7 U.S.C. § 2014"),
                Source(citation="Ohio Admin. Code 5101:4-1-03"),
            ],
            authority_status=AuthorityStatus.AGENCY_GUIDANCE,
            confidence=0.85,
            maintainer="odjfs-snap-unit@agency.gov",
            exceptions=[],
            dependencies=["federal-poverty-guidelines"],
            approved_by="system-seed",
        ),
        EditableRule(
            rule_id="ohio-ui-filing",
            version="1.1.0",
            status=RuleStatus.PUBLISHED,
            effective_date=date(2024, 1, 1),
            category="Unemployment Insurance",
            description=(
                "Ohio workers separated from employment involuntarily should file "
                "for unemployment insurance benefits promptly."
            ),
            conditions=ConditionGroup(
                boolean="and",
                conditions=[
                    Condition(field="separation_type", operator="eq", value="involuntary"),
                ],
            ),
            actions=ActionTemplate(
                answer="You should file for unemployment insurance benefits as soon as possible after your job ends.",
                next_actions=[
                    NextAction(description="File your initial unemployment claim with the state workforce agency."),
                    NextAction(description="Continue filing weekly claims while you are unemployed and eligible."),
                    NextAction(description="Document your work-search activities as required by state rules."),
                ],
                consequences=[
                    Consequence(
                        description="Waiting to file may reduce or delay your benefit payments.",
                        severity="warning",
                    ),
                ],
            ),
            sources=[
                Source(citation="Ohio Rev. Code § 4141.28"),
                Source(citation="Ohio Admin. Code 4141-35-01"),
            ],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            confidence=0.90,
            maintainer="odjfs-ui-unit@agency.gov",
            exceptions=[],
            dependencies=["ohio-wage-history", "able-and-available-requirement"],
            approved_by="system-seed",
        ),
    ]
