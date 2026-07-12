"""FastAPI application for the FairNotice Open Legal-Answer API."""

from __future__ import annotations

import time
from typing import Any

from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from fairnotice import FactPattern, Receipt, RuleEngine
from fairnotice.catalog import get_ruleset, list_supported_combinations
from fairnotice.models import NoApplicableRuleError

from .analytics import router as analytics_router, record_event, EventType
from .auth import require_api_key
from .cache import cache_key, get_cache
from .change_notification import router as change_router
from .corrections import router as corrections_router
from .escalation import router as escalation_router
from .integrations import router as integrations_router
from .navigators import router as navigators_router
from .pilot import router as pilot_router
from .rate_limit import check_rate_limit
from .rules_admin import router as rules_admin_router
from .security import SecurityHeadersMiddleware, get_abuse_monitor
from .source_catalog import bootstrap_catalog, router as source_catalog_router
from .store import get_receipt, list_receipts, save_receipt
from .users import (
    router as auth_router,
    receipts_router,
    sharing_router,
    User,
    _get_current_user,
)

app = FastAPI(
    title="FairNotice Open Legal-Answer API",
    description=(
        "Public REST API providing access to designated official answers "
        "from the FairNotice pilot."
    ),
    version="0.8.0",
)

_app_start_time = time.time()

app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rules_admin_router)
app.include_router(source_catalog_router)
app.include_router(integrations_router)
app.include_router(navigators_router)
app.include_router(escalation_router)
app.include_router(change_router)
app.include_router(corrections_router)
app.include_router(auth_router)
app.include_router(receipts_router)
app.include_router(sharing_router)
app.include_router(analytics_router)
app.include_router(pilot_router)


@app.on_event("startup")
def _seed_source_catalog() -> None:
    """Load the baseline federal legal sources on application startup."""
    bootstrap_catalog()


# Default engine used by endpoints that are not scoped to a specific fact pattern.
_engine = RuleEngine(get_ruleset("OH", "involuntary_job_loss"))


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    """Combined dependency: valid API key + rate limit check."""
    check_rate_limit(api_key)
    return api_key


@app.post("/answers", response_model=dict[str, Any])
def create_answer(
    facts: FactPattern,
    current_user: User | None = Depends(_get_current_user),
    _api_key: str = Depends(_rate_limited),
):
    """Submit a fact pattern and receive a Fair Notice Receipt."""
    try:
        cache = get_cache()
        key = cache_key("ruleset", facts.jurisdiction.upper(), facts.life_event)
        ruleset = cache.get(key)
        if ruleset is None:
            ruleset = get_ruleset(facts.jurisdiction, facts.life_event)
            cache.set(key, ruleset, ttl_seconds=300)
        engine = RuleEngine(ruleset)
        receipt = engine.evaluate(facts)
    except NoApplicableRuleError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    if current_user is not None:
        receipt.owner_id = current_user.user_id
    save_receipt(receipt)
    record_event(
        EventType.RECEIPT_GENERATED,
        jurisdiction=facts.jurisdiction,
        life_event=facts.life_event,
        variant=receipt.language_variant,
    )
    return receipt.model_dump()


@app.get("/answers/{receipt_id}", response_model=dict[str, Any])
def read_answer(receipt_id: str, _api_key: str = Depends(_rate_limited)):
    """Retrieve a previously generated Fair Notice Receipt by ID."""
    receipt = get_receipt(receipt_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )
    return receipt.model_dump()


@app.get("/sources/{citation}", response_model=dict[str, Any])
def verify_source(citation: str, _api_key: str = Depends(_rate_limited)):
    """Look up a source cited in the active ruleset by its citation string."""
    for rule in _engine.ruleset.rules:
        for source in rule.sources:
            if source.citation == citation:
                return {
                    "citation": source.citation,
                    "url": source.url,
                    "description": source.description,
                    "rule_id": rule.rule_id,
                    "authority_status": rule.authority_status,
                }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Source not found",
    )


@app.get("/rules/{rule_id}/versions", response_model=dict[str, Any])
def list_rule_versions(rule_id: str, _api_key: str = Depends(_rate_limited)):
    """Return version history for a rule in the active ruleset.

    The pilot ruleset currently contains one published version per rule.
    """
    for rule in _engine.ruleset.rules:
        if rule.rule_id == rule_id:
            return {
                "rule_id": rule.rule_id,
                "versions": [
                    {
                        "version": rule.version,
                        "effective_date": rule.effective_date.isoformat(),
                        "authority_status": rule.authority_status,
                        "confidence": rule.confidence,
                        "maintainer": rule.maintainer,
                    }
                ],
            }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Rule not found",
    )


@app.get("/ruleset-changes", response_model=dict[str, Any])
def change_feed(_api_key: str = Depends(_rate_limited)):
    """Return a feed of effective-date events for the default ruleset."""
    events = []
    for rule in _engine.ruleset.rules:
        events.append(
            {
                "event_type": "rule_effective",
                "rule_id": rule.rule_id,
                "version": rule.version,
                "effective_date": rule.effective_date.isoformat(),
                "authority_status": rule.authority_status,
            }
        )
    return {
        "legal_version": _engine.ruleset.legal_version.model_dump(),
        "events": sorted(events, key=lambda e: e["effective_date"]),
    }


@app.get("/combinations", response_model=list[dict[str, str]])
def list_combinations(_api_key: str = Depends(_rate_limited)):
    """List all supported jurisdiction + life_event combinations."""
    return list_supported_combinations()


@app.get("/health", response_model=dict[str, Any])
def health_check():
    """Return system health and basic performance metrics."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": round(time.time() - _app_start_time, 3),
        "receipt_count": len(list_receipts()),
        "supported_combinations": len(list_supported_combinations()),
        "cache": get_cache().stats(),
    }


@app.get("/admin/security/abuse-summary", response_model=dict[str, Any])
def abuse_summary(
    _api_key: str = Depends(require_api_key),
):
    """Return a summary of blocked API keys and rate-limit violations."""
    return get_abuse_monitor().summary()


@app.get("/dependencies", response_model=dict[str, Any])
def list_all_dependencies(_api_key: str = Depends(_rate_limited)):
    """Return the full dependency graph for all supported rulesets."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    dependency_ids: set[str] = set()

    for combo in list_supported_combinations():
        ruleset = get_ruleset(combo["jurisdiction"], combo["life_event"])
        for rule in ruleset.rules:
            nodes.append({
                "id": rule.rule_id,
                "type": "rule",
                "label": rule.category,
                "jurisdiction": ruleset.jurisdiction,
                "life_event": ruleset.life_event,
                "version": rule.version,
                "authority_status": rule.authority_status,
                "confidence": rule.confidence,
                "maintainer": rule.maintainer,
            })
            for dep in rule.dependencies:
                dependency_ids.add(dep)
                edges.append({"source": rule.rule_id, "target": dep, "type": "depends_on"})
            for source in rule.sources:
                nodes.append({
                    "id": source.citation,
                    "type": "source",
                    "label": source.citation,
                    "url": source.url,
                    "description": source.description,
                })
                edges.append({"source": rule.rule_id, "target": source.citation, "type": "cites"})

    for dep_id in dependency_ids:
        if not any(n["id"] == dep_id for n in nodes):
            nodes.append({
                "id": dep_id,
                "type": "dependency",
                "label": dep_id.replace("-", " ").title(),
            })

    return {"nodes": nodes, "edges": edges}


@app.get("/receipts/{receipt_id}/authority-chain", response_model=dict[str, Any])
def receipt_authority_chain(
    receipt_id: str,
    _api_key: str = Depends(_rate_limited),
):
    """Return the authority chain for a specific receipt."""
    receipt = get_receipt(receipt_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )

    try:
        ruleset = get_ruleset(receipt.jurisdiction, receipt.life_event)
    except NoApplicableRuleError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    applied_rules = []
    facts = FactPattern(**receipt.facts_assumed)
    for rule in ruleset.rules:
        if rule.applies(facts):
            applied_rules.append({
                "rule_id": rule.rule_id,
                "category": rule.category,
                "version": rule.version,
                "authority_status": rule.authority_status,
                "confidence": rule.confidence,
                "sources": [s.model_dump() for s in rule.sources],
                "dependencies": rule.dependencies,
            })

    return {
        "receipt_id": receipt.receipt_id,
        "jurisdiction": receipt.jurisdiction,
        "life_event": receipt.life_event,
        "legal_version": receipt.legal_version.model_dump(),
        "applied_rules": applied_rules,
        "all_sources": [
            s.model_dump() for s in receipt.elements.sources
        ],
    }
