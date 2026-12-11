"""Automated tests for schema validation, SSRF, deterministic verification, and Studio API."""

import json
from pathlib import Path
from fastapi.testclient import TestClient
import jsonschema
import pytest

from app.config import ROOT_DIR
from app.db import init_db
from app.main import app
from app.research.deduplicate import compute_content_hash, normalize_url
from app.research.fetch import UnsafeURLError, validate_public_url
from app.verification.citations import check_citations
from app.verification.legal import check_legal_and_temporal
from app.verification.numerical import check_numerical_consistency
from app.verification.quotations import check_quotations


def test_sample_fixture_validates_against_schema():
    schema = json.loads((ROOT_DIR / "shared" / "schemas" / "article_package.v1.schema.json").read_text(encoding="utf-8"))
    fixture = json.loads((ROOT_DIR / "shared" / "fixtures" / "sample_delimitation.v1.json").read_text(encoding="utf-8"))
    jsonschema.validate(instance=fixture, schema=schema)


def test_ssrf_blocks_loopback_and_private_ips():
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://127.0.0.1:8080/admin")
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://localhost/wp-json")
    with pytest.raises(UnsafeURLError):
        validate_public_url("file:///etc/passwd")


def test_deterministic_citation_checks():
    sources = {
        "SRC-01": {"source_id": "SRC-01", "original_url": "https://indiacode.nic.in/act", "retrieval_status": "full_document"},
        "SRC-02": {"source_id": "SRC-02", "original_url": "https://example.in/news", "retrieval_status": "snippet_only"},
    }
    html = "<p>Claim one [cite:SRC-999] and claim two [cite:SRC-02].</p>"
    findings = check_citations(perspective_id="centre", html_text=html, sources_by_id=sources)
    severities = {f.severity for f in findings}
    assert "critical" in severities  # SRC-999 fabricated
    assert "medium" in severities    # SRC-02 snippet_only


def test_deterministic_quotation_check():
    passages = [{"passage_text": "The Court held that basic structure cannot be amended by Parliament."}]
    ok = check_quotations(
        perspective_id="centre",
        text='The bench noted that "basic structure cannot be amended by Parliament".',
        passages=passages,
    )
    assert ok == []

    bad = check_quotations(
        perspective_id="centre",
        text='The Court held that "parliamentary supremacy overrides all fundamental rights".',
        passages=passages,
    )
    assert len(bad) == 1
    assert bad[0].severity == "critical"


def test_deterministic_numerical_and_pp_checks():
    text = "Increasing the tax rate from 10% to 12% is a 2% increase. Combined allocations of 120 crore and 85 crore equal 220 crore."
    findings = check_numerical_consistency(perspective_id="centre_right", text=text, passages=[])
    sources = {f.check_source for f in findings}
    assert "deterministic_math" in sources
    assert len(findings) == 2


def test_deterministic_legal_and_temporal_checks():
    text = "Criminal procedure in India is currently governed exclusively by the CrPC 1973. The Draft Digital Competition Bill is now binding federal law."
    findings = check_legal_and_temporal(perspective_id="far_left", text=text)
    severities = {f.severity for f in findings}
    assert "high" in severities      # CrPC 1973
    assert "critical" in severities  # Draft Bill presented as binding law


def test_url_normalization_and_hash():
    u1 = normalize_url("https://Example.IN/article/?utm_source=x&id=5")
    u2 = normalize_url("https://example.in/article?id=5")
    assert u1 == u2
    assert compute_content_hash("Hello   World") == compute_content_hash("hello world")


def test_studio_dashboard_and_origin_guard(tmp_path, monkeypatch):
    db_file = str(tmp_path / "test.sqlite")
    init_db(db_file)
    monkeypatch.setenv("STUDIO_DB_PATH", db_file)

    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200
        assert "The Fifth View Studio" in r.text

        # Cross-origin POST should be blocked
        r_csrf = client.post(
            "/topics/create",
            data={"title": "Evil"},
            headers={"origin": "https://evil.example.com"},
        )
        assert r_csrf.status_code == 403
