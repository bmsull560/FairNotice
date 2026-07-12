"""National legal source catalog and ingestion utilities.

This module supports scaling FairNotice to national coverage by providing a
uniform interface for federal and state legal sources, citation normalization,
and ingestion provenance tracking.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class SourceProvenance(BaseModel):
    """Provenance metadata for an ingested legal source."""

    ingestion_id: str
    source_system: str
    source_url: str | None = None
    ingested_at: datetime
    raw_format: str  # xml, json, html, txt, etc.
    raw_checksum: str | None = None


class LegalSource(BaseModel):
    """A normalized legal source in the national catalog."""

    source_id: str
    citation: str
    normalized_citation: str
    title: str
    description: str | None = None
    jurisdiction: str  # "US" for federal, state abbreviation otherwise
    source_type: str  # statute, regulation, guidance, decision
    effective_date: date | None = None
    url: str | None = None
    provenance: SourceProvenance | None = None
    related_citations: list[str] = Field(default_factory=list)
    text_summary: str | None = None


class IngestionRun(BaseModel):
    """Record of a bulk ingestion job."""

    ingestion_id: str
    started_at: datetime
    completed_at: datetime | None = None
    source_system: str
    sources_ingested: int = 0
    status: str = "running"  # running, completed, failed
    error_message: str | None = None


def normalize_citation(citation: str) -> str:
    """Return a normalized form of a legal citation for matching.

    Examples:
        "29 U.S.C. § 1162" -> "29_usc_1162"
        "26 C.F.R. § 54.4980B-6" -> "26_cfr_54.4980b-6"
        "Ohio Rev. Code § 3923.38" -> "oh_rev_code_3923.38"
    """
    normalized = citation.lower()
    # Normalize common abbreviations before stripping periods.
    normalized = normalized.replace("u.s.c.", "usc")
    normalized = normalized.replace("c.f.r.", "cfr")
    # Remove section symbols and common punctuation used inconsistently.
    normalized = normalized.replace("§", " ")
    normalized = re.sub(r"[,;()\[\]]", " ", normalized)
    # Compact whitespace and replace with underscores.
    normalized = re.sub(r"\s+", "_", normalized.strip())
    # Remove stray periods from abbreviations that may remain, but keep
    # periods that are part of numeric section identifiers (e.g., 54.4980b).
    normalized = re.sub(r"(?<!\d)\.(?!\d)", "", normalized)
    return normalized


def parse_usc_citation(citation: str) -> dict[str, Any] | None:
    """Parse a United States Code citation into title and section."""
    match = re.search(r"(\d+)\s+U\.?S\.?C\.?\s*§?\s*([\d\.\-a-zA-Z]+)", citation)
    if match:
        return {"title": int(match.group(1)), "section": match.group(2)}
    return None


def parse_cfr_citation(citation: str) -> dict[str, Any] | None:
    """Parse a Code of Federal Regulations citation into title and section."""
    match = re.search(r"(\d+)\s+C\.?F\.?R\.?\s*§?\s*([\d\.\-a-zA-Z]+)", citation)
    if match:
        return {"title": int(match.group(1)), "section": match.group(2)}
    return None


class SourceCatalog:
    """In-memory catalog of legal sources with search and ingestion tracking."""

    def __init__(self) -> None:
        self._sources: dict[str, LegalSource] = {}
        self._runs: dict[str, IngestionRun] = {}
        self._by_normalized: dict[str, list[str]] = {}

    def ingest(self, source: LegalSource) -> None:
        """Add or update a source in the catalog."""
        self._sources[source.source_id] = source
        normalized = source.normalized_citation
        self._by_normalized.setdefault(normalized, []).append(source.source_id)

    def get(self, source_id: str) -> LegalSource | None:
        return self._sources.get(source_id)

    def find_by_citation(self, citation: str) -> list[LegalSource]:
        normalized = normalize_citation(citation)
        source_ids = self._by_normalized.get(normalized, [])
        return [self._sources[sid] for sid in source_ids]

    def search(
        self,
        query: str | None = None,
        jurisdiction: str | None = None,
        source_type: str | None = None,
    ) -> list[LegalSource]:
        """Search sources by keyword and optional filters."""
        results = list(self._sources.values())
        if jurisdiction:
            results = [s for s in results if s.jurisdiction.upper() == jurisdiction.upper()]
        if source_type:
            results = [s for s in results if s.source_type.lower() == source_type.lower()]
        if query:
            query_lower = query.lower()
            results = [
                s
                for s in results
                if (
                    query_lower in s.citation.lower()
                    or (s.title and query_lower in s.title.lower())
                    or (s.description and query_lower in s.description.lower())
                )
            ]
        return results

    def start_ingestion_run(self, source_system: str) -> IngestionRun:
        now = datetime.now(timezone.utc)
        ingestion_id = f"ing-{now.strftime('%Y%m%d%H%M%S')}-{now.microsecond:06d}"
        run = IngestionRun(
            ingestion_id=ingestion_id,
            started_at=now,
            source_system=source_system,
        )
        self._runs[ingestion_id] = run
        return run

    def complete_ingestion_run(
        self, ingestion_id: str, sources_ingested: int, error_message: str | None = None
    ) -> IngestionRun | None:
        run = self._runs.get(ingestion_id)
        if run is None:
            return None
        run.completed_at = datetime.now(timezone.utc)
        run.sources_ingested = sources_ingested
        run.status = "failed" if error_message else "completed"
        run.error_message = error_message
        return run

    def list_runs(self) -> list[IngestionRun]:
        return list(self._runs.values())

    def all_sources(self) -> list[LegalSource]:
        return list(self._sources.values())

    def reset(self) -> None:
        self._sources.clear()
        self._runs.clear()
        self._by_normalized.clear()


# Global catalog instance.
_default_catalog: SourceCatalog | None = None


def get_default_catalog() -> SourceCatalog:
    global _default_catalog
    if _default_catalog is None:
        _default_catalog = SourceCatalog()
    return _default_catalog


def reset_default_catalog() -> None:
    global _default_catalog
    _default_catalog = None


def seed_federal_sources(catalog: SourceCatalog | None = None) -> SourceCatalog:
    """Seed the catalog with a representative set of federal pilot sources."""
    catalog = catalog or get_default_catalog()
    sources = [
        LegalSource(
            source_id="usc-29-1162",
            citation="29 U.S.C. § 1162",
            normalized_citation=normalize_citation("29 U.S.C. § 1162"),
            title="Continuation coverage requirements",
            description="COBRA continuation coverage qualifying events and election rights.",
            jurisdiction="US",
            source_type="statute",
            url="https://www.law.cornell.edu/uscode/text/29/1162",
        ),
        LegalSource(
            source_id="cfr-26-54.4980B-6",
            citation="26 C.F.R. § 54.4980B-6",
            normalized_citation=normalize_citation("26 C.F.R. § 54.4980B-6"),
            title="COBRA election procedures",
            description="IRS regulations governing COBRA election notices and deadlines.",
            jurisdiction="US",
            source_type="regulation",
            url="https://www.law.cornell.edu/cfr/text/26/54.4980B-6",
        ),
        LegalSource(
            source_id="usc-26-6109",
            citation="26 U.S.C. § 6109",
            normalized_citation=normalize_citation("26 U.S.C. § 6109"),
            title="Employer identification numbers",
            description="Federal requirement for employer identification numbers.",
            jurisdiction="US",
            source_type="statute",
            url="https://www.law.cornell.edu/uscode/text/26/6109",
        ),
        LegalSource(
            source_id="usc-8-1324a",
            citation="8 U.S.C. § 1324a",
            normalized_citation=normalize_citation("8 U.S.C. § 1324a"),
            title="Employment eligibility verification",
            description="Form I-9 employment eligibility verification requirements.",
            jurisdiction="US",
            source_type="statute",
            url="https://www.law.cornell.edu/uscode/text/8/1324a",
        ),
    ]
    for source in sources:
        catalog.ingest(source)
    return catalog
