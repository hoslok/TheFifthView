"""Tests for the Research Provider Architecture Amendment (Exa, tool runner, per-stage models, eval harness)."""

import json
import pytest

from app.config import StudioSettings
from app.db import get_connection, init_db
from app.eval.runner import run_evaluation
from app.llm.openrouter import OpenRouterClient
from app.llm.tool_runner import ControlledToolRunner, safe_eval_math
from app.research.exa import ExaResearchProvider


def test_per_stage_model_configuration(monkeypatch):
    monkeypatch.setenv("OPENROUTER_DEFAULT_MODEL", "amazon/ergo-1.0")
    monkeypatch.setenv("MODEL_VERIFIER", "anthropic/claude-3.7-sonnet")
    monkeypatch.setenv("MODEL_PERSPECTIVE_WRITE", "google/gemini-2.5-pro")

    s = StudioSettings()
    assert s.model_for_stage("research_plan") == "amazon/ergo-1.0"
    assert s.model_for_stage("perspective_write") == "google/gemini-2.5-pro"
    assert s.model_for_stage("semantic_verify") == "anthropic/claude-3.7-sonnet"


def test_safe_eval_math_blocks_code_injection():
    assert safe_eval_math("(12 - 10) / 10 * 100") == pytest.approx(20.0)
    with pytest.raises(Exception):
        safe_eval_math("__import__('os').system('echo hacked')")


@pytest.mark.asyncio
async def test_controlled_tool_runner_allowlist_and_validation(tmp_path):
    db_file = str(tmp_path / "tools.sqlite")
    init_db(db_file)
    settings = StudioSettings(studio_db_path=db_file)
    llm = OpenRouterClient(settings)
    runner = ControlledToolRunner(llm=llm, db_path=db_file, max_iterations=4)

    # Disallowed tool
    res_bad = json.loads(await runner.execute_tool("TOP-1", "run_shell", '{"cmd":"ls"}', 2.5))
    assert "not in allowlist" in res_bad["error"]

    # Deterministic calculation tool
    res_math = json.loads(await runner.execute_tool("TOP-1", "calculate_deterministic", '{"expression":"120 + 85"}', 2.5))
    assert res_math["result"] == 205.0

    # SSRF-blocked fetch_source tool
    res_ssrf = json.loads(await runner.execute_tool("TOP-1", "fetch_source", '{"url":"http://127.0.0.1:8080/secret"}', 2.5))
    assert "error" in res_ssrf


@pytest.mark.asyncio
async def test_exa_provider_records_cost_and_parses_results(tmp_path, monkeypatch):
    db_file = str(tmp_path / "exa.sqlite")
    init_db(db_file)
    conn = get_connection(db_file)
    conn.execute(
        "INSERT INTO topics (topic_id, title, max_budget_usd, status, wp_external_id, created_at, updated_at) "
        "VALUES ('TOP-EXA', 'Delimitation', 2.5, 'running', 'ext-1', '2026-12-10T00:00:00Z', '2026-12-10T00:00:00Z')"
    )
    conn.commit()
    conn.close()

    settings = StudioSettings(studio_db_path=db_file, exa_api_key="test-exa-key")
    provider = ExaResearchProvider(settings)

    class MockResp:
        def raise_for_status(self): pass
        def json(self):
            return {
                "costDollars": {"total": 0.007},
                "results": [
                    {
                        "url": "https://legislative.gov.in/constitution-of-india/",
                        "title": "Constitution of India",
                        "publishedDate": "2024-01-01",
                        "text": "Article 81 governs composition of Lok Sabha.",
                        "highlights": ["Article 81 governs composition of Lok Sabha."],
                    }
                ],
            }

    class MockAsyncClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def post(self, *a, **kw): return MockResp()

    monkeypatch.setattr("app.research.exa.httpx.AsyncClient", MockAsyncClient)
    items = await provider.search(topic_id="TOP-EXA", query="Article 81 India", limit=5)
    assert len(items) == 1
    assert items[0].provider == "exa:search"
    assert "Article 81" in items[0].snippet

    conn = get_connection(db_file)
    row = conn.execute("SELECT provider_tool, confirmed_cost_usd FROM cost_ledger WHERE topic_id = 'TOP-EXA'").fetchone()
    conn.close()
    assert row["provider_tool"] == "exa:/search"
    assert row["confirmed_cost_usd"] == pytest.approx(0.007)


@pytest.mark.asyncio
async def test_three_topic_evaluation_dry_run(tmp_path):
    db_file = str(tmp_path / "eval.sqlite")
    settings = StudioSettings(studio_db_path=db_file)
    results = await run_evaluation(settings, live=False)
    assert len(results) == 3
    assert all(r["structured_package_valid"] is True for r in results)
