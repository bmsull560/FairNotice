"""Source catalog API for national legal source ingestion."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from fairnotice.source_catalog import (
    get_default_catalog,
    reset_default_catalog,
    seed_federal_sources,
)

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/sources/catalog", tags=["source-catalog"])


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    """Combined dependency: valid API key + rate limit check."""
    check_rate_limit(api_key)
    return api_key


def bootstrap_catalog() -> dict[str, Any]:
    """Reset the catalog, seed federal sources, and record an ingestion run.

    This is invoked during application startup and may be re-triggered via the
    seed endpoint in testing or disaster-recovery scenarios.
    """
    reset_default_catalog()
    catalog = get_default_catalog()
    run = catalog.start_ingestion_run("federal_seed")
    seed_federal_sources(catalog)
    completed = catalog.complete_ingestion_run(
        run.ingestion_id,
        sources_ingested=len(catalog.all_sources()),
    )
    return {
        "ingestion_id": completed.ingestion_id if completed else run.ingestion_id,
        "sources_ingested": len(catalog.all_sources()),
        "status": completed.status if completed else run.status,
    }


@router.post("/seed", response_model=dict[str, Any])
def seed_catalog(_api_key: str = Depends(_rate_limited)) -> dict[str, Any]:
    """Re-seed the source catalog with the federal baseline."""
    return bootstrap_catalog()


@router.get("/search", response_model=list[dict[str, Any]])
def search_sources(
    query: str | None = Query(None),
    jurisdiction: str | None = Query(None),
    source_type: str | None = Query(None),
    _api_key: str = Depends(_rate_limited),
) -> list[dict[str, Any]]:
    """Search the national legal source catalog."""
    catalog = get_default_catalog()
    results = catalog.search(
        query=query,
        jurisdiction=jurisdiction,
        source_type=source_type,
    )
    return [source.model_dump() for source in results]


@router.get("/runs", response_model=list[dict[str, Any]])
def list_ingestion_runs(_api_key: str = Depends(_rate_limited)) -> list[dict[str, Any]]:
    """Return the audit log of bulk ingestion runs."""
    catalog = get_default_catalog()
    return [run.model_dump() for run in catalog.list_runs()]
