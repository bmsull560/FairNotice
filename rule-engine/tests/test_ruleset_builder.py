"""Tests for the multi-state ruleset builder."""

from datetime import date

import pytest

from fairnotice.catalog import get_ruleset
from fairnotice.models import (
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
from fairnotice.ruleset_builder import (
    RuleConflictError,
    RuleSetBuilder,
    validate_ruleset,
)


def _base_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.employer_size >= 20

    def apply(facts: FactPattern) -> RuleOutput:
        return RuleOutput(
            category="COBRA Continuation Coverage",
            answer="Federal COBRA applies.",
            next_actions=[],
            consequences=[],
            sources=[Source(citation="29 U.S.C. § 1162")],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(protected=True, remedies=[], conditions=[]),
            confidence=0.98,
        )

    return Rule(
        rule_id="federal-cobra-base",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="COBRA Continuation Coverage",
        description="Federal COBRA base rule.",
        sources=[Source(citation="29 U.S.C. § 1162")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.98,
        maintainer="dol@agency.gov",
        applies=applies,
        apply=apply,
    )


def _state_override_rule() -> Rule:
    def applies(facts: FactPattern) -> bool:
        return facts.employer_size >= 1

    def apply(facts: FactPattern) -> RuleOutput:
        return RuleOutput(
            category="COBRA Continuation Coverage",
            answer="State mini-COBRA applies.",
            next_actions=[],
            consequences=[],
            sources=[Source(citation="State Code § 123")],
            authority_status=AuthorityStatus.BINDING_STATUTE,
            reliance_status=RelianceStatus(protected=True, remedies=[], conditions=[]),
            confidence=0.95,
        )

    return Rule(
        rule_id="state-mini-cobra",
        version="1.0.0",
        effective_date=date(2024, 1, 1),
        category="COBRA Continuation Coverage",
        description="State mini-COBRA override.",
        sources=[Source(citation="State Code § 123")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="state@agency.gov",
        applies=applies,
        apply=apply,
    )


def test_federal_base_plus_state_rules():
    legal_version = LegalVersion(
        statutes="usc-2026-07-01",
        regulations="cfr-2026-07-01",
        guidance="agency-guidance-2026-07-01",
        decisions="court-feed-2026-07-01",
    )
    builder = RuleSetBuilder(jurisdiction="FL", life_event="involuntary_job_loss", legal_version=legal_version)
    ruleset = (
        builder.add_federal_base([_base_rule()])
        .add_state_layer([_state_override_rule()], overrides=["federal-cobra-base"])
        .build()
    )

    assert ruleset.jurisdiction == "FL"
    assert ruleset.life_event == "involuntary_job_loss"
    rule_ids = {r.rule_id for r in ruleset.rules}
    assert "state-mini-cobra" in rule_ids
    assert "federal-cobra-base" not in rule_ids


def test_conflict_detection():
    legal_version = LegalVersion(
        statutes="usc-2026-07-01",
        regulations="cfr-2026-07-01",
        guidance="agency-guidance-2026-07-01",
        decisions="court-feed-2026-07-01",
    )
    builder = RuleSetBuilder(jurisdiction="FL", life_event="involuntary_job_loss", legal_version=legal_version)

    # Federal and state rules in same category with different confidence trigger conflict.
    with pytest.raises(RuleConflictError):
        (
            builder.add_federal_base([_base_rule()])
            .add_state_layer([_state_override_rule()])  # no override marker
            .build()
        )


def test_validate_ruleset():
    ruleset = get_ruleset("OH", "involuntary_job_loss")
    sample = FactPattern(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        separation_date=date(2026, 6, 15),
        employer_size=450,
        separation_type="involuntary",
        household_size=3,
        monthly_income=0,
        current_health_coverage=True,
        has_401k=False,
        language_preference="en",
    )
    report = validate_ruleset(ruleset, sample)
    assert report["jurisdiction"] == "OH"
    assert report["life_event"] == "involuntary_job_loss"
    assert report["total_rules"] >= 1
    assert report["sample_evaluation"]["ok"] is True


def test_validate_ruleset_no_applicable_rule():
    ruleset = get_ruleset("OH", "involuntary_job_loss")
    sample = FactPattern(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        separation_date=date(2026, 6, 15),
        employer_size=450,
        separation_type="involuntary",
        household_size=3,
        monthly_income=0,
        current_health_coverage=True,
        has_401k=False,
        language_preference="en",
    )
    # Make the ruleset empty to trigger no-applicable-rule.
    empty_ruleset = ruleset.model_copy(update={"rules": []})
    report = validate_ruleset(empty_ruleset, sample)
    assert report["sample_evaluation"]["ok"] is False
