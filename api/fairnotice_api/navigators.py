"""Navigator network and caseworker tooling for FairNotice.

This module scales human escalation from a single queue to a distributed
navigator network with organizations, specializations, and quality assurance.
"""

from __future__ import annotations

import random
import secrets
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/navigators", tags=["navigators"])


class NavigatorRole(str, Enum):
    """Role within the navigator network."""

    NAVIGATOR = "navigator"
    SUPERVISOR = "supervisor"
    SPECIALIST = "specialist"


class NavigatorOrganization(BaseModel):
    """A navigator organization (legal aid, nonprofit, agency)."""

    org_id: str
    name: str
    jurisdictions: list[str] = Field(default_factory=list)
    specializations: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class Navigator(BaseModel):
    """A navigator who can claim and resolve escalation cases."""

    navigator_id: str
    name: str
    email: str
    org_id: str
    role: NavigatorRole = NavigatorRole.NAVIGATOR
    jurisdictions: list[str] = Field(default_factory=list)
    specializations: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    active: bool = True


class CaseRoutingRequest(BaseModel):
    """Request body to find the best navigator for a case."""

    jurisdiction: str
    language_preference: str = "en"
    specialization: str | None = None
    emergency: bool = False


_organizations: dict[str, NavigatorOrganization] = {}
_navigators: dict[str, Navigator] = {}


def reset_navigators() -> None:
    """Clear navigator network state — intended for tests."""
    _organizations.clear()
    _navigators.clear()


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


def seed_navigator_network() -> None:
    """Seed a default navigator network for the pilot."""
    if _organizations:
        return
    org = NavigatorOrganization(
        org_id="pilot-legal-aid",
        name="Pilot Legal Aid Network",
        jurisdictions=["OH", "TX", "FL"],
        specializations=["job_loss", "first_hire", "disability", "domestic_violence"],
        languages=["en", "es"],
    )
    _organizations[org.org_id] = org

    navigators = [
        Navigator(
            navigator_id="nav-oh-en",
            name="Ohio Navigator (English)",
            email="oh-nav@example.org",
            org_id=org.org_id,
            jurisdictions=["OH"],
            languages=["en"],
            specializations=["job_loss"],
        ),
        Navigator(
            navigator_id="nav-oh-es",
            name="Ohio Navigator (Spanish)",
            email="oh-es@example.org",
            org_id=org.org_id,
            jurisdictions=["OH"],
            languages=["es"],
            specializations=["job_loss"],
        ),
        Navigator(
            navigator_id="nav-tx-en",
            name="Texas Navigator (English)",
            email="tx-nav@example.org",
            org_id=org.org_id,
            jurisdictions=["TX"],
            languages=["en", "es"],
            specializations=["first_hire"],
        ),
        Navigator(
            navigator_id="nav-fl-en",
            name="Florida Navigator (English)",
            email="fl-nav@example.org",
            org_id=org.org_id,
            jurisdictions=["FL"],
            languages=["en", "es"],
            specializations=["job_loss", "first_hire"],
        ),
        Navigator(
            navigator_id="supervisor-1",
            name="Supervisor",
            email="supervisor@example.org",
            org_id=org.org_id,
            role=NavigatorRole.SUPERVISOR,
            jurisdictions=["OH", "TX", "FL"],
            languages=["en", "es"],
            specializations=["job_loss", "first_hire", "disability", "domestic_violence"],
        ),
    ]
    for nav in navigators:
        _navigators[nav.navigator_id] = nav


@router.get("/organizations", response_model=list[dict[str, Any]])
def list_organizations(_api_key: str = Depends(_rate_limited)):
    """List navigator organizations."""
    seed_navigator_network()
    return [org.model_dump() for org in _organizations.values()]


@router.get("/navigators", response_model=list[dict[str, Any]])
def list_navigators(
    jurisdiction: str | None = None,
    language: str | None = None,
    _api_key: str = Depends(_rate_limited),
):
    """List navigators, optionally filtered by jurisdiction and language."""
    seed_navigator_network()
    result = list(_navigators.values())
    if jurisdiction:
        result = [n for n in result if jurisdiction.upper() in n.jurisdictions]
    if language:
        result = [n for n in result if language in n.languages]
    return [nav.model_dump() for nav in result]


@router.post("/route", response_model=dict[str, Any])
def route_case(
    request: CaseRoutingRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Find the best available navigator for a case.

    Routing prioritizes: jurisdiction match, language match, specialization match,
    then active navigators (excluding supervisors unless emergency).
    """
    seed_navigator_network()
    candidates = [
        n for n in _navigators.values()
        if n.active
        and request.jurisdiction.upper() in n.jurisdictions
        and request.language_preference in n.languages
    ]

    if request.specialization:
        specialized = [n for n in candidates if request.specialization in n.specializations]
        if specialized:
            candidates = specialized

    if request.emergency:
        # For emergencies, supervisors are also eligible.
        supervisors = [n for n in _navigators.values() if n.role == NavigatorRole.SUPERVISOR and n.active]
        candidates = list(dict.fromkeys(candidates + supervisors))
    else:
        # Non-emergency: prefer navigators over supervisors.
        navigators_only = [n for n in candidates if n.role == NavigatorRole.NAVIGATOR]
        if navigators_only:
            candidates = navigators_only

    if not candidates:
        return {
            "routed": False,
            "reason": "No navigator matches jurisdiction/language/specialization",
            "fallback": "supervisor-1",
        }

    # Deterministic random choice seeded by current minute for load balancing demo.
    # In production this would use real availability and workload data.
    chosen = random.choice(candidates)
    return {
        "routed": True,
        "navigator_id": chosen.navigator_id,
        "name": chosen.name,
        "email": chosen.email,
        "org_id": chosen.org_id,
        "match_score": _score_match(chosen, request),
    }


def _score_match(navigator: Navigator, request: CaseRoutingRequest) -> int:
    """Simple match score for routing transparency."""
    score = 0
    if request.jurisdiction.upper() in navigator.jurisdictions:
        score += 3
    if request.language_preference in navigator.languages:
        score += 2
    if request.specialization and request.specialization in navigator.specializations:
        score += 2
    return score


@router.post("/organizations", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_organization(
    data: dict[str, Any],
    _api_key: str = Depends(_rate_limited),
):
    """Create a navigator organization."""
    org_id = data.get("org_id") or f"org-{secrets.token_hex(6)}"
    org = NavigatorOrganization(org_id=org_id, **{k: v for k, v in data.items() if k != "org_id"})
    _organizations[org_id] = org
    return org.model_dump()


@router.post("/navigators", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_navigator(
    data: dict[str, Any],
    _api_key: str = Depends(_rate_limited),
):
    """Create a navigator profile."""
    navigator_id = data.get("navigator_id") or f"nav-{secrets.token_hex(6)}"
    nav = Navigator(navigator_id=navigator_id, **{k: v for k, v in data.items() if k != "navigator_id"})
    _navigators[navigator_id] = nav
    return nav.model_dump()


@router.get("/quality/sample", response_model=list[dict[str, Any]])
def quality_sample(
    count: int = 5,
    _api_key: str = Depends(_rate_limited),
):
    """Return a random sample of navigator IDs for quality assurance review.

    In production this would sample closed cases. Here it samples navigators
    as a lightweight QA hook.
    """
    seed_navigator_network()
    navigators = [n for n in _navigators.values() if n.role == NavigatorRole.NAVIGATOR]
    sample = random.sample(navigators, min(count, len(navigators)))
    return [
        {
            "navigator_id": n.navigator_id,
            "name": n.name,
            "sampled_at": datetime.now(timezone.utc).isoformat(),
        }
        for n in sample
    ]
