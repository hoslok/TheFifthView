"""Studio Web UI routes: Dashboard, Topic Creation, Claim-Level Review, and WP Export."""

from datetime import datetime, timezone
import json
from pathlib import Path
import uuid

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.db import get_connection
from app.jobs import LocalJobManager
from app.llm.openrouter import OpenRouterClient
from app.pipeline.orchestrator import PipelineOrchestrator
from app.research.exa import ExaResearchProvider
from app.research.search import OpenRouterWebSearchProvider
from app.verification.report import get_review_report
from app.wordpress.client import WordPressClient


TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
router = APIRouter()

_job_manager: LocalJobManager | None = None


def get_job_manager() -> LocalJobManager:
    global _job_manager
    if _job_manager is None:
        _job_manager = LocalJobManager(get_settings().studio_db_path)
    return _job_manager


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    settings = get_settings()
    conn = get_connection(settings.studio_db_path)
    try:
        topics = [
            dict(r)
            for r in conn.execute("SELECT * FROM topics ORDER BY updated_at DESC LIMIT 50").fetchall()
        ]
        spend_row = conn.execute(
            "SELECT COALESCE(SUM(COALESCE(confirmed_cost_usd, estimated_cost_usd)), 0.0) AS total FROM cost_ledger"
        ).fetchone()
        total_spend = round(float(spend_row["total"]), 4) if spend_row else 0.0
    finally:
        conn.close()

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "topics": topics,
            "total_spend": total_spend,
            "default_budget": settings.default_max_topic_budget_usd,
        },
    )


@router.post("/topics/create")
async def create_topic(
    title: str = Form(...),
    working_headline: str = Form(""),
    instructions: str = Form(""),
    max_budget_usd: float = Form(2.50),
):
    settings = get_settings()
    topic_id = f"TOP-{uuid.uuid4().hex[:8]}"
    ext_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection(settings.studio_db_path)
    try:
        conn.execute(
            """
            INSERT INTO topics (
                topic_id, title, working_headline, instructions,
                max_budget_usd, status, wp_external_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
            """,
            (topic_id, title.strip(), working_headline.strip(), instructions.strip(), max_budget_usd, ext_id, now, now),
        )
        conn.commit()
    finally:
        conn.close()
    return RedirectResponse(url=f"/topics/{topic_id}", status_code=303)


@router.get("/topics/{topic_id}", response_class=HTMLResponse)
async def topic_detail(request: Request, topic_id: str):
    settings = get_settings()
    conn = get_connection(settings.studio_db_path)
    try:
        row = conn.execute("SELECT * FROM topics WHERE topic_id = ?", (topic_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Topic not found")
        topic = dict(row)
        pkg_row = conn.execute(
            "SELECT output_json FROM pipeline_runs WHERE topic_id = ? AND stage_name = 'article_package' AND status = 'completed' ORDER BY completed_at DESC LIMIT 1",
            (topic_id,),
        ).fetchone()
        package = json.loads(pkg_row["output_json"]) if pkg_row else None
        spend_row = conn.execute(
            "SELECT COALESCE(SUM(COALESCE(confirmed_cost_usd, estimated_cost_usd)), 0.0) AS total FROM cost_ledger WHERE topic_id = ?",
            (topic_id,),
        ).fetchone()
        topic_spend = round(float(spend_row["total"]), 4) if spend_row else 0.0
    finally:
        conn.close()

    report = get_review_report(settings.studio_db_path, topic_id)
    return templates.TemplateResponse(
        request,
        "topic_detail.html",
        {
            "topic": topic,
            "package": package,
            "report": report,
            "topic_spend": topic_spend,
            "is_running": get_job_manager().is_running(topic_id),
        },
    )


@router.post("/topics/{topic_id}/run")
async def run_topic_pipeline(topic_id: str):
    settings = get_settings()
    jobs = get_job_manager()
    llm = OpenRouterClient(settings)
    if settings.exa_api_key and settings.research_provider in ("exa", "hybrid"):
        search = ExaResearchProvider(settings)
    else:
        search = OpenRouterWebSearchProvider(llm, engine=settings.openrouter_search_engine)
    orch = PipelineOrchestrator(settings, llm, search, jobs)

    jobs.start(topic_id, lambda: orch.run_full_pipeline(topic_id))
    return RedirectResponse(url=f"/topics/{topic_id}", status_code=303)


@router.post("/topics/{topic_id}/cancel")
async def cancel_topic_pipeline(topic_id: str):
    get_job_manager().cancel(topic_id)
    return RedirectResponse(url=f"/topics/{topic_id}", status_code=303)


@router.post("/topics/{topic_id}/findings/{finding_id}/resolve")
async def resolve_finding(
    topic_id: str,
    finding_id: str,
    resolution: str = Form("overridden_by_human"),
    human_note: str = Form(""),
):
    settings = get_settings()
    conn = get_connection(settings.studio_db_path)
    try:
        conn.execute(
            "UPDATE verification_findings SET status = ?, human_note = ?, reviewed_at = ? WHERE finding_id = ? AND topic_id = ?",
            (resolution, human_note.strip(), datetime.now(timezone.utc).isoformat(), finding_id, topic_id),
        )
        conn.commit()
    finally:
        conn.close()
    return RedirectResponse(url=f"/topics/{topic_id}", status_code=303)


@router.get("/topics/{topic_id}/download")
async def download_package_json(topic_id: str):
    settings = get_settings()
    conn = get_connection(settings.studio_db_path)
    try:
        row = conn.execute(
            "SELECT output_json FROM pipeline_runs WHERE topic_id = ? AND stage_name = 'article_package' AND status = 'completed' ORDER BY completed_at DESC LIMIT 1",
            (topic_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Article package not generated yet.")
        pkg = json.loads(row["output_json"])
    finally:
        conn.close()

    return JSONResponse(
        content=pkg,
        headers={"Content-Disposition": f'attachment; filename="{pkg["slug"]}.v1.json"'},
    )


@router.post("/topics/{topic_id}/export-wp")
async def export_to_wordpress(topic_id: str):
    settings = get_settings()
    conn = get_connection(settings.studio_db_path)
    try:
        row = conn.execute(
            "SELECT output_json FROM pipeline_runs WHERE topic_id = ? AND stage_name = 'article_package' AND status = 'completed' ORDER BY completed_at DESC LIMIT 1",
            (topic_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Article package not generated yet.")
        pkg = json.loads(row["output_json"])
    finally:
        conn.close()

    wp = WordPressClient(settings)
    res = await wp.export_draft(pkg)
    conn = get_connection(settings.studio_db_path)
    try:
        conn.execute(
            "UPDATE topics SET wp_post_id = ?, status = 'exported', updated_at = ? WHERE topic_id = ?",
            (res.get("post_id"), datetime.now(timezone.utc).isoformat(), topic_id),
        )
        conn.commit()
    finally:
        conn.close()

    return RedirectResponse(url=f"/topics/{topic_id}", status_code=303)
