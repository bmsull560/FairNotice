"""Catalog of rule sets by jurisdiction and life event."""

from __future__ import annotations

from .models import FactPattern, NoApplicableRuleError, RuleSet
from .rules import (
    florida_first_hire_ruleset,
    florida_job_loss_ruleset,
    ohio_first_hire_ruleset,
    ohio_job_loss_ruleset,
    texas_first_hire_ruleset,
)

# Registry: jurisdiction -> life_event -> RuleSet factory
_RULESET_REGISTRY: dict[str, dict[str, callable]] = {
    "OH": {
        "involuntary_job_loss": ohio_job_loss_ruleset,
        "hiring_first_employee": ohio_first_hire_ruleset,
    },
    "TX": {
        "hiring_first_employee": texas_first_hire_ruleset,
    },
    "FL": {
        "involuntary_job_loss": florida_job_loss_ruleset,
        "hiring_first_employee": florida_first_hire_ruleset,
    },
}


def register_ruleset(jurisdiction: str, life_event: str, factory: callable) -> None:
    """Register a ruleset factory for a jurisdiction and life event."""
    _RULESET_REGISTRY.setdefault(jurisdiction, {})[life_event] = factory


def get_ruleset(jurisdiction: str, life_event: str) -> RuleSet:
    """Return the ruleset for the given jurisdiction and life event."""
    try:
        return _RULESET_REGISTRY[jurisdiction.upper()][life_event]()
    except KeyError as exc:
        raise NoApplicableRuleError(
            f"No ruleset found for {life_event} in {jurisdiction}"
        ) from exc


def list_supported_combinations() -> list[dict[str, str]]:
    """Return all supported jurisdiction + life_event combinations."""
    result = []
    for jurisdiction, events in _RULESET_REGISTRY.items():
        for life_event in events:
            result.append({"jurisdiction": jurisdiction, "life_event": life_event})
    return result
