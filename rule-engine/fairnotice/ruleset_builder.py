"""Multi-state ruleset builder with federal base + state override support.

This module lets FairNotice scale beyond hard-coded per-state rulesets by
assembling rules from layers:

1. Federal base rules (apply in every state unless overridden).
2. State override rules (replace or extend federal rules for that state).
3. Exception rules (handle special cases like mini-COBRA, church plans, etc.).

The builder detects conflicts when a federal rule and a state rule would both
apply to the same facts, and resolves them deterministically using authority
status and explicit override markers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import (
    AuthorityStatus,
    FactPattern,
    LegalVersion,
    NoApplicableRuleError,
    Rule,
    RuleSet,
)


@dataclass
class RuleLayer:
    """A layer of rules from a jurisdiction or federal base."""

    name: str
    rules: list[Rule]
    is_federal: bool = False
    overrides: list[str] | None = None

    def __post_init__(self) -> None:
        if self.overrides is None:
            self.overrides = []


class RuleConflictError(Exception):
    """Raised when two rules conflict and cannot be resolved automatically."""


class RuleSetBuilder:
    """Build a RuleSet by combining federal base and state override layers."""

    def __init__(self, jurisdiction: str, life_event: str, legal_version: LegalVersion) -> None:
        self.jurisdiction = jurisdiction.upper()
        self.life_event = life_event
        self.legal_version = legal_version
        self._layers: list[RuleLayer] = []

    def add_federal_base(self, rules: list[Rule]) -> "RuleSetBuilder":
        """Add the federal base layer."""
        self._layers.append(RuleLayer(name="federal", rules=rules, is_federal=True))
        return self

    def add_state_layer(
        self,
        rules: list[Rule],
        overrides: list[str] | None = None,
    ) -> "RuleSetBuilder":
        """Add a state-specific layer with optional federal rule overrides."""
        self._layers.append(
            RuleLayer(
                name=self.jurisdiction,
                rules=rules,
                is_federal=False,
                overrides=overrides or [],
            )
        )
        return self

    def add_exception_layer(self, rules: list[Rule]) -> "RuleSetBuilder":
        """Add an exception layer for special cases (church plans, etc.)."""
        self._layers.append(RuleLayer(name="exceptions", rules=rules, is_federal=False))
        return self

    def build(self, validate: bool = True) -> RuleSet:
        """Assemble and return the final RuleSet.

        If validate is True, run conflict detection and raise RuleConflictError
        for unresolved conflicts.
        """
        # Start with federal rules.
        federal_rules: list[Rule] = []
        for layer in self._layers:
            if layer.is_federal:
                federal_rules.extend(layer.rules)

        # Apply state overrides and additions.
        state_rules: list[Rule] = []
        state_overrides: set[str] = set()
        for layer in self._layers:
            if not layer.is_federal and layer.name != "exceptions":
                state_rules.extend(layer.rules)
                state_overrides.update(layer.overrides or [])

        # Federal rules that are explicitly overridden by a state are removed.
        active_federal = [
            r for r in federal_rules if r.rule_id not in state_overrides
        ]

        # Exception rules apply on top.
        exception_rules: list[Rule] = []
        for layer in self._layers:
            if layer.name == "exceptions":
                exception_rules.extend(layer.rules)

        combined = active_federal + state_rules + exception_rules

        if validate:
            conflicts = self._detect_conflicts(combined)
            if conflicts:
                detail = "; ".join(
                    f"{a} vs {b} (facts: {facts})" for a, b, facts in conflicts
                )
                raise RuleConflictError(f"Unresolved rule conflicts: {detail}")

        if not combined:
            raise NoApplicableRuleError(
                f"No rules available for {self.life_event} in {self.jurisdiction}"
            )

        return RuleSet(
            jurisdiction=self.jurisdiction,
            life_event=self.life_event,
            legal_version=self.legal_version,
            rules=combined,
        )

    def _detect_conflicts(
        self, rules: list[Rule]
    ) -> list[tuple[str, str, dict[str, Any]]]:
        """Detect unresolved conflicts between rules.

        Two rules conflict if they have the same category but different
        authority_status or confidence, and neither explicitly overrides the
        other. This is a conservative check for the builder, not runtime.
        """
        conflicts: list[tuple[str, str, dict[str, Any]]] = []
        by_category: dict[str, list[Rule]] = {}
        for rule in rules:
            by_category.setdefault(rule.category, []).append(rule)

        for category, cat_rules in by_category.items():
            # Skip if only one rule in category.
            if len(cat_rules) < 2:
                continue

            # If all rules are binding statute/regulation and same confidence, no conflict.
            statuses = {r.authority_status for r in cat_rules}
            confidences = {r.confidence for r in cat_rules}
            if (
                len(statuses) == 1
                and len(confidences) == 1
                and statuses.pop() in (AuthorityStatus.BINDING_STATUTE, AuthorityStatus.BINDING_REGULATION)
            ):
                continue

            # Report a sample conflict fact pattern.
            sample_facts: dict[str, Any] = {"jurisdiction": self.jurisdiction, "life_event": self.life_event}
            conflicts.append(
                (
                    cat_rules[0].rule_id,
                    cat_rules[1].rule_id,
                    sample_facts,
                )
            )

        return conflicts


def validate_ruleset(ruleset: RuleSet, sample_facts: FactPattern | None = None) -> dict[str, Any]:
    """Validate a ruleset and return a report.

    Optionally evaluate against sample facts to confirm at least one rule applies.
    """
    from .engine import RuleEngine

    report = {
        "jurisdiction": ruleset.jurisdiction,
        "life_event": ruleset.life_event,
        "total_rules": len(ruleset.rules),
        "categories": sorted({r.category for r in ruleset.rules}),
        "authority_statuses": sorted({r.authority_status.value for r in ruleset.rules}),
        "low_confidence_rules": [
            {"rule_id": r.rule_id, "confidence": r.confidence}
            for r in ruleset.rules
            if r.confidence < 0.95
        ],
        "sample_evaluation": None,
    }

    if sample_facts is not None:
        engine = RuleEngine(ruleset)
        try:
            receipt = engine.evaluate(sample_facts)
            report["sample_evaluation"] = {
                "applicable_rules": len(receipt.elements.answer.split("\n\n")),
                "receipt_id": receipt.receipt_id,
                "ok": True,
            }
        except NoApplicableRuleError as exc:
            report["sample_evaluation"] = {"ok": False, "error": str(exc)}

    return report
