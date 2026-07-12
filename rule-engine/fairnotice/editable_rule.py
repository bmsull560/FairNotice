"""Editable, data-driven rules and a JSON condition evaluator.

This module converts the hard-coded rule functions into a serializable,
editor-friendly format that the agency rule editor can create and modify.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .models import (
    AuthorityStatus,
    Consequence,
    FactPattern,
    NextAction,
    RelianceStatus,
    RuleOutput,
    Source,
)


class RuleStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Condition(BaseModel):
    """A single field comparison."""

    field: str
    operator: str  # eq, neq, gt, gte, lt, lte, in
    value: Any


class ConditionGroup(BaseModel):
    """A boolean group of conditions."""

    boolean: str = "and"  # and, or
    conditions: list[Condition | dict[str, Any]] = Field(default_factory=list)


class ActionTemplate(BaseModel):
    """Templates for rule outputs, supporting fact placeholders.

    Placeholders use Jinja2-style `{{ fact_name }}` syntax.
    """

    answer: str
    next_actions: list[NextAction] = Field(default_factory=list)
    consequences: list[Consequence] = Field(default_factory=list)


class EditableRule(BaseModel):
    """A fully serializable rule that can be authored in the agency editor."""

    rule_id: str
    version: str
    status: RuleStatus = RuleStatus.DRAFT
    effective_date: date
    category: str
    description: str
    conditions: ConditionGroup
    actions: ActionTemplate
    sources: list[Source] = Field(default_factory=list)
    authority_status: AuthorityStatus
    confidence: float = 1.0
    maintainer: str
    exceptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    approved_by: str | None = None
    approval_notes: str | None = None

    def evaluate(self, facts: FactPattern) -> RuleOutput | None:
        """Return the rule output if conditions match, otherwise None."""
        if not _evaluate_group(self.conditions, facts):
            return None
        return RuleOutput(
            category=self.category,
            answer=_render_template(self.actions.answer, facts),
            next_actions=[
                NextAction(
                    description=_render_template(na.description, facts),
                    deadline=na.deadline,
                    where=_render_template(na.where, facts) if na.where else None,
                    resource_url=na.resource_url,
                )
                for na in self.actions.next_actions
            ],
            consequences=[
                Consequence(
                    description=_render_template(c.description, facts),
                    severity=c.severity,
                )
                for c in self.actions.consequences
            ],
            sources=self.sources,
            authority_status=self.authority_status,
            reliance_status=_default_reliance(self.authority_status),
            confidence=self.confidence,
        )

    def bump_version(self) -> None:
        """Increment the patch version."""
        parts = self.version.split(".")
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            major, minor, patch = (int(p) for p in parts)
            self.version = f"{major}.{minor}.{patch + 1}"
        else:
            self.version = f"{self.version}.1"


def _evaluate_group(group: ConditionGroup, facts: FactPattern) -> bool:
    results = []
    for cond in group.conditions:
        if isinstance(cond, Condition):
            results.append(_evaluate_condition(cond, facts))
        elif isinstance(cond, dict):
            nested = ConditionGroup(**cond)
            results.append(_evaluate_group(nested, facts))

    if not results:
        return True
    if group.boolean == "or":
        return any(results)
    return all(results)


def _evaluate_condition(condition: Condition, facts: FactPattern) -> bool:
    fact_value = getattr(facts, condition.field, None)
    op = condition.operator
    target = condition.value

    if op == "eq":
        return fact_value == target
    if op == "neq":
        return fact_value != target
    if op == "gt":
        return fact_value > target
    if op == "gte":
        return fact_value >= target
    if op == "lt":
        return fact_value < target
    if op == "lte":
        return fact_value <= target
    if op == "in":
        return fact_value in target

    raise ValueError(f"Unknown operator: {op}")


def _render_template(template: str, facts: FactPattern) -> str:
    result = template
    for key, value in facts.model_dump().items():
        result = result.replace(f"{{{{ {key} }}}}", str(value))
    return result


def _default_reliance(authority: AuthorityStatus) -> RelianceStatus:
    if authority in (AuthorityStatus.BINDING_STATUTE, AuthorityStatus.BINDING_REGULATION):
        return RelianceStatus(
            protected=True,
            remedies=["penalty_protection", "correction_period_30d"],
            conditions=["good_faith_disclosure", "material_error"],
        )
    return RelianceStatus(
        protected=False,
        remedies=[],
        conditions=[],
    )
