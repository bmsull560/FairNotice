"""Tests for the national legal source catalog."""

from fairnotice.source_catalog import (
    SourceCatalog,
    normalize_citation,
    parse_cfr_citation,
    parse_usc_citation,
    seed_federal_sources,
)


def test_normalize_citation_usc():
    assert normalize_citation("29 U.S.C. § 1162") == "29_usc_1162"


def test_normalize_citation_cfr():
    assert normalize_citation("26 C.F.R. § 54.4980B-6") == "26_cfr_54.4980b-6"


def test_parse_usc_citation():
    result = parse_usc_citation("29 U.S.C. § 1162")
    assert result == {"title": 29, "section": "1162"}


def test_parse_cfr_citation():
    result = parse_cfr_citation("26 C.F.R. § 54.4980B-6")
    assert result == {"title": 26, "section": "54.4980B-6"}


def test_catalog_ingest_and_search():
    catalog = SourceCatalog()
    seed_federal_sources(catalog)
    results = catalog.search(query="COBRA")
    assert len(results) >= 1
    assert any("COBRA" in (s.title or "").upper() for s in results)


def test_catalog_find_by_citation():
    catalog = SourceCatalog()
    seed_federal_sources(catalog)
    matches = catalog.find_by_citation("29 U.S.C. § 1162")
    assert len(matches) == 1
    assert matches[0].source_id == "usc-29-1162"


def test_catalog_filter_by_jurisdiction():
    catalog = SourceCatalog()
    seed_federal_sources(catalog)
    results = catalog.search(jurisdiction="US", source_type="statute")
    assert len(results) >= 1
    assert all(s.jurisdiction == "US" for s in results)
    assert all(s.source_type == "statute" for s in results)


def test_ingestion_run_tracking():
    catalog = SourceCatalog()
    run = catalog.start_ingestion_run("usc_bulk")
    assert run.status == "running"
    completed = catalog.complete_ingestion_run(run.ingestion_id, sources_ingested=100)
    assert completed is not None
    assert completed.status == "completed"
    assert completed.sources_ingested == 100
