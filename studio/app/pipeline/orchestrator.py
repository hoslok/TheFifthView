"""Durable stage-by-stage editorial pipeline orchestrator."""

from datetime import datetime, timezone
import json
import uuid
from typing import Optional

import jsonschema

from app.claims.extractor import extract_claims_from_text
from app.config import StudioSettings
from app.db import get_connection
from app.evidence.repository import EvidenceRepository
from app.jobs import LocalJobManager
from app.llm.openrouter import OpenRouterClient
from app.llm.prompt_loader import load_prompt
from app.models import EvidencePassage, SourceRecord
from app.research.deduplicate import compute_content_hash, normalize_url
from app.research.dossier import build_research_dossier
from app.research.extract import extract_html_passages, extract_pdf_passages
from app.research.fetch import UnsafeURLError, safe_fetch
from app.research.provider import ResearchProvider
from app.research.source_classifier import classify_source
from app.verification.citations import check_citations
from app.verification.cross_perspective import check_cross_perspective_consistency
from app.verification.legal import check_legal_and_temporal
from app.verification.numerical import check_numerical_consistency
from app.verification.publication_gate import evaluate_studio_gate
from app.verification.quotations import check_quotations
from app.verification.semantic import verify_claim_semantically


PERSPECTIVE_DESCRIPTIONS = {
    "far_left": "Far Left: structural egalitarianism, labour & welfare rights, public ownership, democratic decentralisation.",
    "centre_left": "Centre Left: social democracy, constitutional rights, regulated markets, targeted welfare, cooperative federalism.",
    "centre": "Centre: institutional pragmatism, evidence-weighted trade-offs, fiscal & constitutional balance.",
    "centre_right": "Centre Right: market efficiency, fiscal discipline, ease of enterprise, administrative modernisation, state autonomy.",
    "far_right": "Far Right: national sovereignty, cultural continuity, strong unitary state capacity, decisive security & market nationalism.",
}


class PipelineOrchestrator:
    def __init__(
        self,
        settings: StudioSettings,
        llm: OpenRouterClient,
        research_provider: ResearchProvider,
        jobs: LocalJobManager,
    ) -> None:
        self.settings = settings
        self.llm = llm
        self.research = research_provider
        self.jobs = jobs
        self.repo = EvidenceRepository(settings.studio_db_path)

    def _get_stage_output(self, topic_id: str, stage_name: str) -> Optional[dict]:
        conn = get_connection(self.settings.studio_db_path)
        try:
            row = conn.execute(
                "SELECT output_json FROM pipeline_runs WHERE topic_id = ? AND stage_name = ? AND status = 'completed' ORDER BY completed_at DESC LIMIT 1",
                (topic_id, stage_name),
            ).fetchone()
            return json.loads(row["output_json"]) if row and row["output_json"] else None
        finally:
            conn.close()

    def _save_stage(self, topic_id: str, stage_name: str, output: dict, prompt_version: str = "1.0") -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = get_connection(self.settings.studio_db_path)
        try:
            conn.execute(
                """
                INSERT INTO pipeline_runs (run_id, topic_id, stage_name, status, prompt_version, output_json, started_at, completed_at)
                VALUES (?, ?, ?, 'completed', ?, ?, ?, ?)
                """,
                (
                    f"RUN-{uuid.uuid4().hex[:10]}",
                    topic_id,
                    stage_name,
                    prompt_version,
                    json.dumps(output),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE topics SET current_stage = ?, updated_at = ? WHERE topic_id = ?",
                (stage_name, now, topic_id),
            )
            conn.commit()
        finally:
            conn.close()

    async def run_full_pipeline(self, topic_id: str) -> dict:
        conn = get_connection(self.settings.studio_db_path)
        try:
            topic = dict(conn.execute("SELECT * FROM topics WHERE topic_id = ?", (topic_id,)).fetchone())
            conn.execute("UPDATE topics SET status = 'running', updated_at = ? WHERE topic_id = ?", (datetime.now(timezone.utc).isoformat(), topic_id))
            conn.commit()
        finally:
            conn.close()

        budget = float(topic["max_budget_usd"])
        title = topic["title"]

        # Stage 1 & 2: Research Plan
        plan = self._get_stage_output(topic_id, "research_plan")
        if not plan:
            ps = load_prompt(self.settings.prompts_dir, "research_plan")
            resp = await self.llm.chat_completion(
                topic_id=topic_id,
                stage_name="research_plan",
                model=self.settings.model_for_stage("research_plan"),
                messages=[
                    {"role": "system", "content": ps.system_prompt},
                    {"role": "user", "content": f"Topic: {title}\nInstructions: {topic.get('instructions') or ''}"},
                ],
                topic_budget_usd=budget,
                max_tokens=ps.max_tokens,
                temperature=ps.temperature,
                json_mode=True,
            )
            plan = OpenRouterClient.parse_json_content(resp.content)
            self._save_stage(topic_id, "research_plan", plan, ps.version)

        if self.jobs.is_cancelled(topic_id):
            return {"status": "paused"}

        # Stage 3: Bounded Internet Research + Local SSRF-safe Retrieval
        research_done = self._get_stage_output(topic_id, "internet_research")
        if not research_done:
            queries = plan.get("search_queries", [title])[: self.settings.max_search_queries_per_topic]
            seen_urls: set[str] = set()
            src_idx = 1
            for q in queries[:6]:
                if self.jobs.is_cancelled(topic_id):
                    return {"status": "paused"}
                results = await self.research.search(topic_id=topic_id, query=q, limit=5, topic_budget_usd=budget)
                for item in results:
                    norm_u = normalize_url(item.url)
                    if norm_u in seen_urls:
                        continue
                    seen_urls.add(norm_u)
                    sid = f"SRC-{src_idx:02d}"
                    src_idx += 1
                    stype = classify_source(item.url, item.title, item.publisher)
                    r_status = "snippet_only"
                    method = "search_snippet"
                    chash = ""
                    passages = []
                    try:
                        fetched = await safe_fetch(item.url)
                        r_status = fetched.retrieval_status
                        if r_status == "full_document":
                            if "pdf" in fetched.content_type or item.url.lower().endswith(".pdf"):
                                passages, method = extract_pdf_passages(fetched.body)
                            else:
                                passages, method = extract_html_passages(fetched.body, fetched.final_url)
                            if not passages:
                                r_status = "extraction_failed"
                            else:
                                chash = compute_content_hash(" ".join(p.passage_text for p in passages))
                    except UnsafeURLError:
                        r_status = "access_denied"
                    except Exception:
                        r_status = "source_unavailable"

                    self.repo.save_source(
                        topic_id,
                        SourceRecord(
                            source_id=sid,
                            original_url=item.url,
                            canonical_url=norm_u,
                            title=item.title,
                            publisher=item.publisher,
                            publication_date=item.publication_date,
                            source_type=stype,
                            retrieval_status=r_status,
                            retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
                            content_hash=chash,
                            extraction_method=method,
                        ),
                    )
                    for idx, p in enumerate(passages[:25], start=1):
                        self.repo.save_passage(
                            topic_id,
                            EvidencePassage(
                                evidence_id=f"EV-{sid}-{idx:02d}",
                                source_id=sid,
                                passage_text=p.passage_text,
                                section_heading=p.section_heading,
                                page_number=p.page_number,
                                extraction_confidence=p.extraction_confidence,
                                passage_hash=p.passage_hash,
                            ),
                        )
            self._save_stage(topic_id, "internet_research", {"sources_collected": src_idx - 1})

        # Stage 4: Research Dossier
        dossier = self._get_stage_output(topic_id, "research_dossier")
        if not dossier:
            ps = load_prompt(self.settings.prompts_dir, "research_dossier")
            dossier = await build_research_dossier(
                topic_id=topic_id,
                topic_title=title,
                repo=self.repo,
                llm=self.llm,
                prompt_spec=ps,
                topic_budget_usd=budget,
            )
            self._save_stage(topic_id, "research_dossier", dossier, ps.version)

        # Stage 5: Shared Background
        shared_bg = self._get_stage_output(topic_id, "shared_background")
        if not shared_bg:
            ps = load_prompt(self.settings.prompts_dir, "shared_background")
            resp = await self.llm.chat_completion(
                topic_id=topic_id,
                stage_name="shared_background",
                messages=[
                    {"role": "system", "content": ps.system_prompt},
                    {"role": "user", "content": f"Topic: {title}\nDossier:\n{json.dumps(dossier)}"},
                ],
                topic_budget_usd=budget,
                max_tokens=ps.max_tokens,
                temperature=ps.temperature,
                json_mode=True,
            )
            shared_bg = OpenRouterClient.parse_json_content(resp.content)
            self._save_stage(topic_id, "shared_background", shared_bg, ps.version)

        # Stage 6 & 7: Five Perspectives (individually cached)
        perspectives: dict = {}
        ps_write = load_prompt(self.settings.prompts_dir, "perspective_write")
        for pkey, pdesc in PERSPECTIVE_DESCRIPTIONS.items():
            if self.jobs.is_cancelled(topic_id):
                return {"status": "paused"}
            stage_key = f"perspective_{pkey}"
            pdata = self._get_stage_output(topic_id, stage_key)
            if not pdata:
                resp = await self.llm.chat_completion(
                    topic_id=topic_id,
                    stage_name=stage_key,
                    model=self.settings.model_for_stage("perspective_write"),
                    messages=[
                        {"role": "system", "content": ps_write.system_prompt},
                        {
                            "role": "user",
                            "content": (
                                f"Topic: {title}\nPerspective Mandate: {pdesc}\n"
                                f"Shared Background:\n{json.dumps(shared_bg)}\n"
                                f"Research Dossier:\n{json.dumps(dossier)}"
                            ),
                        },
                    ],
                    topic_budget_usd=budget,
                    max_tokens=ps_write.max_tokens,
                    temperature=ps_write.temperature,
                    json_mode=True,
                )
                pdata = OpenRouterClient.parse_json_content(resp.content)
                pdata["id"] = pkey
                pdata["label"] = pkey.replace("_", " ").title()
                self._save_stage(topic_id, stage_key, pdata, ps_write.version)
            perspectives[pkey] = pdata

        # Stage 8 & 9: Deterministic + Semantic Verification
        verify_done = self._get_stage_output(topic_id, "verification")
        if not verify_done:
            sources_list = self.repo.list_sources(topic_id)
            sources_by_id = {s["source_id"]: s for s in sources_list}
            all_passages = self.repo.list_passages(topic_id)
            ps_extract = load_prompt(self.settings.prompts_dir, "claim_extract")
            ps_verify = load_prompt(self.settings.prompts_dir, "semantic_verify")

            for pkey, pdata in perspectives.items():
                body = pdata.get("body_html", "")
                for f in (
                    check_citations(perspective_id=pkey, html_text=body, sources_by_id=sources_by_id)
                    + check_quotations(perspective_id=pkey, text=body, passages=all_passages)
                    + check_numerical_consistency(perspective_id=pkey, text=body, passages=all_passages)
                    + check_legal_and_temporal(perspective_id=pkey, text=body)
                ):
                    self.repo.save_finding(topic_id, f)

                claims = await extract_claims_from_text(
                    topic_id=topic_id,
                    perspective_id=pkey,
                    html_text=body,
                    llm=self.llm,
                    prompt_spec=ps_extract,
                    topic_budget_usd=budget,
                )
                for clm in claims[:15]:
                    self.repo.save_claim(topic_id, clm)
                    _, sem_findings = await verify_claim_semantically(
                        db_path=self.settings.studio_db_path,
                        topic_id=topic_id,
                        claim=clm,
                        llm=self.llm,
                        prompt_spec=ps_verify,
                        topic_budget_usd=budget,
                    )
                    for sf in sem_findings:
                        self.repo.save_finding(topic_id, sf)

            ps_cross = load_prompt(self.settings.prompts_dir, "cross_perspective")
            for cf in await check_cross_perspective_consistency(
                topic_id=topic_id,
                shared_background=shared_bg,
                perspectives=perspectives,
                llm=self.llm,
                prompt_spec=ps_cross,
                topic_budget_usd=budget,
            ):
                self.repo.save_finding(topic_id, cf)
            self._save_stage(topic_id, "verification", {"completed": True})

        # Stage 12: Comparison & SEO + Package Assembly
        comp_seo = self._get_stage_output(topic_id, "comparison_and_seo")
        if not comp_seo:
            ps_comp = load_prompt(self.settings.prompts_dir, "comparison_and_seo")
            resp = await self.llm.chat_completion(
                topic_id=topic_id,
                stage_name="comparison_and_seo",
                messages=[
                    {"role": "system", "content": ps_comp.system_prompt},
                    {"role": "user", "content": f"Topic: {title}\nPerspectives:\n{json.dumps(perspectives)}"},
                ],
                topic_budget_usd=budget,
                max_tokens=ps_comp.max_tokens,
                temperature=ps_comp.temperature,
                json_mode=True,
            )
            comp_seo = OpenRouterClient.parse_json_content(resp.content)
            self._save_stage(topic_id, "comparison_and_seo", comp_seo, ps_comp.version)

        cutoff = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        gate = evaluate_studio_gate(self.repo, topic_id, cutoff)
        sources_export = [
            {
                "source_id": s["source_id"],
                "title": s["title"] or s["original_url"],
                "publisher": s["publisher"] or "",
                "publication_date": s["publication_date"] or "",
                "url": s["original_url"],
                "source_type": s["source_type"],
                "retrieval_date": s["retrieval_timestamp"][:10],
                "retrieval_status": s["retrieval_status"],
            }
            for s in self.repo.list_sources(topic_id)
        ]

        seo = comp_seo.get("seo", {})
        package = {
            "schema_version": "1.0.0",
            "external_id": topic["wp_external_id"],
            "is_dev_fixture": False,
            "title": topic.get("working_headline") or title,
            "slug": seo.get("slug") or f"topic-{topic_id.lower()}",
            "editorial_summary": dossier.get("topic_summary", title)[:550],
            "category": seo.get("category", "Politics and Governance"),
            "tags": seo.get("tags", []),
            "topics": seo.get("topics", []),
            "is_evergreen": True,
            "ads_disabled": False,
            "research_cutoff_date": cutoff,
            "shared_background": shared_bg,
            "perspectives": perspectives,
            "comparison": comp_seo.get("comparison", {"agreements": [], "disagreements": [], "rows": [], "unresolved_questions": []}),
            "sources": sources_export,
            "corrections": [],
            "seo": {
                "seo_title": seo.get("seo_title", title)[:85],
                "meta_description": seo.get("meta_description", title)[:180],
                "image_alt_suggestion": seo.get("image_alt_suggestion", ""),
            },
            "verification_summary": gate.model_dump(),
        }

        schema = json.loads(self.settings.schema_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=package, schema=schema)
        self._save_stage(topic_id, "article_package", package)

        conn = get_connection(self.settings.studio_db_path)
        try:
            conn.execute(
                "UPDATE topics SET status = 'completed', updated_at = ? WHERE topic_id = ?",
                (datetime.now(timezone.utc).isoformat(), topic_id),
            )
            conn.commit()
        finally:
            conn.close()

        return package
