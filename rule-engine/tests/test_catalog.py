"""Tests for the FairNotice ruleset catalog."""

from __future__ import annotations

import pytest

from fairnotice.catalog import get_ruleset, list_supported_combinations
from fairnotice.models import NoApplicableRuleError


def test_get_ohio_job_loss_ruleset():
    ruleset = get_ruleset("OH", "involuntary_job_loss")
    assert ruleset.jurisdiction == "OH"
    assert ruleset.life_event == "involuntary_job_loss"
    assert any(rule.rule_id == "cobra-election-60day" for rule in ruleset.rules)


def test_get_texas_first_hire_ruleset():
    ruleset = get_ruleset("TX", "hiring_first_employee")
    assert ruleset.jurisdiction == "TX"
    assert ruleset.life_event == "hiring_first_employee"
    rule_ids = {rule.rule_id for rule in ruleset.rules}
    assert "federal-ein-first-hire" in rule_ids
    assert "federal-i9-first-hire" in rule_ids
    assert "texas-new-hire-reporting" in rule_ids
    assert "texas-workers-comp-guidance" in rule_ids


def test_get_ruleset_is_case_insensitive_for_jurisdiction():
    ruleset = get_ruleset("tx", "hiring_first_employee")
    assert ruleset.jurisdiction == "TX"


def test_get_missing_ruleset_raises():
    with pytest.raises(NoApplicableRuleError):
        get_ruleset("CA", "involuntary_job_loss")


def test_list_supported_combinations():
    combos = list_supported_combinations()
    assert {"jurisdiction": "OH", "life_event": "involuntary_job_loss"} in combos
    assert {"jurisdiction": "TX", "life_event": "hiring_first_employee"} in combos
