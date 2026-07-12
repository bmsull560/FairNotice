"""Core data models for FairNotice receipts and rules."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field


class AuthorityStatus(str, Enum):
    """Authority status of a legal conclusion."""

    BINDING_STATUTE = "binding_statute"
    BINDING_REGULATION = "binding_regulation"
    AGENCY_GUIDANCE = "agency_guidance"
    INTERPRETATION = "interpretation"
    PREDICTION = "prediction"
    UNRESOLVED = "unresolved"


class Source(BaseModel):
    """A traceable legal authority."""

    citation: str
    url: str | None = None
    description: str | None = None


class NextAction(BaseModel):
    """A concrete step the citizen must take."""

    description: str
    deadline: datetime | None = None
    where: str | None = None
    resource_url: str | None = None


class Consequence(BaseModel):
    """A consequence of action or inaction."""

    description: str
    severity: str = "informational"  # informational, warning, critical


class RelianceStatus(BaseModel):
    """Model Reliance Rule protection status."""

    protected: bool
    remedies: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    explanation: str | None = None


class HumanEscalation(BaseModel):
    """Human escalation path."""

    available: bool = True
    route: str = "live_chat"


class ChallengeRoute(BaseModel):
    """How a user may challenge the answer."""

    method: str
    deadline: str


class LegalVersion(BaseModel):
    """Version pins for the legal sources used."""

    statutes: str
    regulations: str
    guidance: str
    decisions: str


class ReceiptElements(BaseModel):
    """The eleven required receipt elements."""

    answer: str
    next_actions: list[NextAction]
    consequences: list[Consequence]
    sources: list[Source]
    authority_status: AuthorityStatus
    reliance_status: RelianceStatus
    human_escalation: HumanEscalation
    challenge_route: ChallengeRoute
    expiration: datetime
    change_notification: bool = True


class Receipt(BaseModel):
    """A Fair Notice Receipt (FNR) — the central product artifact."""

    receipt_id: str
    version: str
    generated_at: datetime
    legal_version: LegalVersion
    life_event: str
    jurisdiction: str
    facts_assumed: dict[str, Any]
    elements: ReceiptElements
    owner_id: str | None = None
    share_tokens: list[str] = Field(default_factory=list)
    language_variant: str = "plain"  # A/B variant for comprehension testing


class FactPattern(BaseModel):
    """Material facts supplied by the citizen."""

    jurisdiction: str
    life_event: str
    separation_date: date | None = None  # job loss date, or hire date for first-hire
    employer_size: int = 0
    separation_type: str = ""  # involuntary, voluntary, reduction_hours
    household_size: int = 1
    monthly_income: float = 0.0
    current_health_coverage: bool = False
    has_401k: bool = False
    language_preference: str = "en"
    language_variant: str = "plain"  # A/B variant: plain or detailed
    hire_date: date | None = None  # explicit hire date for first-employee flows
    # Optional flags for escalation/vulnerability routing.
    domestic_violence_flag: bool = False
    disability_flag: bool = False


class RuleOutput(BaseModel):
    """The result of applying a single rule to a fact pattern."""

    category: str
    answer: str
    next_actions: list[NextAction]
    consequences: list[Consequence]
    sources: list[Source]
    authority_status: AuthorityStatus
    reliance_status: RelianceStatus
    confidence: float = 1.0


class Rule(BaseModel):
    """A versioned legal rule evaluated by the deterministic engine."""

    rule_id: str
    version: str
    effective_date: date
    category: str
    description: str
    sources: list[Source]
    authority_status: AuthorityStatus
    confidence: float
    maintainer: str
    exceptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    # Predicate returns True when the rule applies to the supplied facts.
    applies: Callable[[FactPattern], bool]
    # Transformer returns the concrete legal output for the supplied facts.
    apply: Callable[[FactPattern], RuleOutput]

    model_config = ConfigDict(arbitrary_types_allowed=True)


class RuleSet(BaseModel):
    """A collection of rules for a given jurisdiction and life event."""

    jurisdiction: str
    life_event: str
    legal_version: LegalVersion
    rules: list[Rule]


class NoApplicableRuleError(Exception):
    """Raised when no rule in the ruleset applies to the given facts."""
