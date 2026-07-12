"""Tests for production source feed adapters and materiality classifier."""

from datetime import datetime, timezone

from fairnotice.change_monitor import ChangeEvent, ChangeMonitor
from fairnotice.feeds import (
    CourtDecisionFeed,
    FederalRegisterFeed,
    MaterialityClassifier,
    RegulationsGovFeed,
    StateStatuteFeed,
    register_production_feeds,
)


def test_federal_register_feed_name():
    feed = FederalRegisterFeed()
    assert feed.name() == "federal_register"
    assert feed.check() == []


def test_regulations_gov_feed_name():
    feed = RegulationsGovFeed()
    assert feed.name() == "regulations_gov"
    assert feed.check() == []


def test_state_statute_feed_name():
    feed = StateStatuteFeed("OH")
    assert feed.name() == "state_statute_oh"
    assert feed.check() == []


def test_court_decision_feed_name():
    feed = CourtDecisionFeed()
    assert feed.name() == "court_decisions"
    assert feed.check() == []


def test_register_production_feeds():
    monitor = ChangeMonitor()
    register_production_feeds(monitor, states=["OH", "FL"])
    assert len(monitor._feeds) == 5  # federal, regulations, court, OH, FL


def test_materiality_classifier():
    classifier = MaterialityClassifier()
    event = ChangeEvent(
        event_id="evt-1",
        source_citation="29 U.S.C. § 1162",
        description="COBRA election deadline extended.",
        detected_at=datetime.now(timezone.utc),
    )
    assert classifier.is_material(event, ["29 U.S.C. § 1162"]) is True
    assert classifier.is_material(event, ["26 U.S.C. § 6109"]) is False


def test_materiality_classifier_non_material():
    classifier = MaterialityClassifier()
    event = ChangeEvent(
        event_id="evt-2",
        source_citation="29 U.S.C. § 1162",
        description="Typographical correction to a heading.",
        detected_at=datetime.now(timezone.utc),
    )
    assert classifier.is_material(event, ["29 U.S.C. § 1162"]) is False


def test_materiality_classifier_rule_id():
    classifier = MaterialityClassifier()
    event = ChangeEvent(
        event_id="evt-3",
        source_citation="29 U.S.C. § 1162",
        rule_id="cobra-election-60day",
        description="Minor formatting update.",
        detected_at=datetime.now(timezone.utc),
    )
    assert classifier.is_material(event, ["29 U.S.C. § 1162"]) is True
