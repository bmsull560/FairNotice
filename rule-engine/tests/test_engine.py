"""Tests for the FairNotice deterministic rule engine and Ohio job-loss rules."""

from __future__ import annotations

from datetime import date

import pytest

from fairnotice import FactPattern, RuleEngine
from fairnotice.models import AuthorityStatus, NoApplicableRuleError
from fairnotice.rules import ohio_job_loss_ruleset


@pytest.fixture
def engine():
    return RuleEngine(ohio_job_loss_ruleset())


@pytest.fixture
def maria_facts():
    return FactPattern(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        separation_date=date(2026, 6, 15),
        employer_size=450,
        separation_type="involuntary",
        household_size=3,
        monthly_income=0,
        current_health_coverage=True,
        has_401k=True,
        language_preference="es",
    )


@pytest.fixture
def david_facts():
    """David has income above SNAP threshold and no health coverage."""
    return FactPattern(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        separation_date=date(2026, 6, 15),
        employer_size=50,
        separation_type="involuntary",
        household_size=2,
        monthly_income=5000,
        current_health_coverage=False,
        language_preference="en",
    )


class TestReceiptGeneration:
    def test_receipt_has_required_elements(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)

        assert receipt.receipt_id.startswith("fnr-2026-")
        assert receipt.jurisdiction == "OH"
        assert receipt.life_event == "involuntary_job_loss"
        assert receipt.legal_version.statutes == "usc-2026-07-01"

        elements = receipt.elements
        assert "COBRA" in elements.answer
        assert "SNAP" in elements.answer
        assert "Unemployment" in elements.answer
        assert len(elements.next_actions) >= 4
        assert elements.sources
        assert elements.human_escalation.available is True
        assert elements.change_notification is True
        assert elements.expiration > receipt.generated_at

    def test_receipt_uses_supplied_facts(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        assert receipt.facts_assumed["employer_size"] == 450
        assert receipt.facts_assumed["language_preference"] == "es"


class TestCobraRule:
    def test_cobra_applies_to_large_employer_with_coverage(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        categories = [na.where for na in receipt.elements.next_actions if na.where]
        assert any("COBRA" in c or "plan administrator" in c for c in categories)
        # Receipt authority reflects the least authoritative matching conclusion
        # because SNAP is agency guidance while COBRA/UI are binding statute.
        assert receipt.elements.authority_status == AuthorityStatus.AGENCY_GUIDANCE

    def test_cobra_deadline_60_days(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        cobra_actions = [
            na for na in receipt.elements.next_actions if na.deadline and "60" in na.description
        ]
        assert cobra_actions
        assert cobra_actions[0].deadline.date() == date(2026, 8, 14)

    def test_cobra_does_not_apply_without_coverage(self, engine):
        facts = FactPattern(
            jurisdiction="OH",
            life_event="involuntary_job_loss",
            separation_date=date(2026, 6, 15),
            employer_size=450,
            separation_type="involuntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=False,
        )
        receipt = engine.evaluate(facts)
        assert "COBRA" not in receipt.elements.answer


class TestSnapRule:
    def test_snap_applies_to_zero_income(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        assert "SNAP" in receipt.elements.answer

    def test_snap_does_not_apply_above_income_limit(self, engine, david_facts):
        receipt = engine.evaluate(david_facts)
        assert "SNAP" not in receipt.elements.answer


class TestUnemploymentRule:
    def test_ui_applies_to_involuntary(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        assert "Unemployment" in receipt.elements.answer
        assert any("ODJFS" in (na.where or "") for na in receipt.elements.next_actions)

    def test_ui_does_not_apply_to_voluntary(self, engine):
        facts = FactPattern(
            jurisdiction="OH",
            life_event="involuntary_job_loss",
            separation_date=date(2026, 6, 15),
            employer_size=50,
            separation_type="voluntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=False,
        )
        receipt = engine.evaluate(facts)
        assert "Unemployment" not in receipt.elements.answer


class TestLocalization:
    def test_spanish_receipt(self, engine, maria_facts):
        receipt = engine.evaluate(maria_facts)
        assert "elegir la cobertura COBRA" in receipt.elements.answer
        assert "desempleo" in receipt.elements.answer.lower()


class TestRelianceStatus:
    def test_partial_protection_when_guidance_included(self, engine, maria_facts):
        # SNAP is agency guidance, COBRA/UI are binding statute =
        # aggregate protection should be False because not every output is protected.
        receipt = engine.evaluate(maria_facts)
        assert receipt.elements.reliance_status.protected is False
        assert "guidance" in receipt.elements.reliance_status.explanation.lower()


class TestNoApplicableRule:
    def test_raises_when_no_rules_apply(self, engine):
        facts = FactPattern(
            jurisdiction="OH",
            life_event="start_business",
            separation_date=date(2026, 6, 15),
            employer_size=0,
            separation_type="voluntary",
            household_size=1,
            monthly_income=0,
            current_health_coverage=False,
        )
        with pytest.raises(NoApplicableRuleError):
            engine.evaluate(facts)
