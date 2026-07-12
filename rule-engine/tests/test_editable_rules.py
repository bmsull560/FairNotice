"""Tests for editable rules and the rule repository."""

from __future__ import annotations

from datetime import date

import pytest

from fairnotice import FactPattern
from fairnotice.editable_rule import (
    ActionTemplate,
    Condition,
    ConditionGroup,
    EditableRule,
    RuleStatus,
)
from fairnotice.models import AuthorityStatus, Source
from fairnotice.rule_repository import RuleRepository


@pytest.fixture
def sample_rule():
    return EditableRule(
        rule_id="test-rule",
        version="1.0.0",
        status=RuleStatus.PUBLISHED,
        effective_date=date(2024, 1, 1),
        category="Test",
        description="A test rule.",
        conditions=ConditionGroup(
            boolean="and",
            conditions=[
                Condition(field="employer_size", operator="gte", value=20),
                Condition(field="current_health_coverage", operator="eq", value=True),
            ],
        ),
        actions=ActionTemplate(
            answer="You qualify.",
            next_actions=[],
            consequences=[],
        ),
        sources=[Source(citation="Test Source")],
        authority_status=AuthorityStatus.BINDING_STATUTE,
        confidence=0.95,
        maintainer="test@example.com",
    )


class TestEditableRuleEvaluation:
    def test_matches_when_all_conditions_true(self, sample_rule):
        facts = FactPattern(
            jurisdiction="OH",
            life_event="involuntary_job_loss",
            separation_date=date(2026, 6, 15),
            employer_size=50,
            separation_type="involuntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=True,
        )
        output = sample_rule.evaluate(facts)
        assert output is not None
        assert output.answer == "You qualify."
        assert output.authority_status == AuthorityStatus.BINDING_STATUTE

    def test_no_match_when_condition_false(self, sample_rule):
        facts = FactPattern(
            jurisdiction="OH",
            life_event="involuntary_job_loss",
            separation_date=date(2026, 6, 15),
            employer_size=5,
            separation_type="involuntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=True,
        )
        assert sample_rule.evaluate(facts) is None

    def test_in_operator(self):
        rule = EditableRule(
            rule_id="in-test",
            version="1.0.0",
            status=RuleStatus.PUBLISHED,
            effective_date=date(2024, 1, 1),
            category="Test",
            description="Test in operator.",
            conditions=ConditionGroup(
                boolean="and",
                conditions=[
                    Condition(field="separation_type", operator="in", value=["involuntary", "voluntary"]),
                ],
            ),
            actions=ActionTemplate(answer="Matches."),
            authority_status=AuthorityStatus.BINDING_STATUTE,
            maintainer="test@example.com",
        )
        facts = FactPattern(
            jurisdiction="OH",
            life_event="involuntary_job_loss",
            separation_date=date(2026, 6, 15),
            employer_size=1,
            separation_type="involuntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=False,
        )
        assert rule.evaluate(facts) is not None


class TestRuleRepository:
    def test_save_and_list(self, sample_rule):
        repo = RuleRepository()
        repo.save(sample_rule)
        rules = repo.list_rules()
        assert len(rules) == 1
        assert rules[0].rule_id == "test-rule"

    def test_version_history(self, sample_rule):
        repo = RuleRepository()
        repo.save(sample_rule)
        sample_rule.bump_version()
        repo.save(sample_rule)
        history = repo.get_history("test-rule")
        assert len(history) == 2
        assert history[0].version == "1.0.1"

    def test_approval_workflow(self, sample_rule):
        sample_rule.status = RuleStatus.DRAFT
        repo = RuleRepository()
        repo.save(sample_rule)

        pending = repo.submit_for_approval("test-rule")
        assert pending is not None
        assert pending.status == RuleStatus.PENDING

        published = repo.approve("test-rule", "approver@example.com", "Looks good")
        assert published is not None
        assert published.status == RuleStatus.PUBLISHED
        assert published.approved_by == "approver@example.com"

    def test_create_draft(self, sample_rule):
        repo = RuleRepository()
        repo.save(sample_rule)
        draft = repo.create_draft(sample_rule, "editor@example.com")
        assert draft.status == RuleStatus.DRAFT
        assert draft.version == "1.0.1"
        assert draft.maintainer == "editor@example.com"
