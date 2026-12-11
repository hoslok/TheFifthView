"""Builds the structured Research Dossier from stored SQLite evidence passages."""

from app.evidence.repository import EvidenceRepository
from app.llm.openrouter import OpenRouterClient
from app.llm.prompt_loader import PromptSpec


async def build_research_dossier(
    *,
    topic_id: str,
    topic_title: str,
    repo: EvidenceRepository,
    llm: OpenRouterClient,
    prompt_spec: PromptSpec,
    topic_budget_usd: float,
) -> dict:
    sources = repo.list_sources(topic_id)
    passages = repo.list_passages(topic_id)

    evidence_blocks = []
    for p in passages[:40]:
        evidence_blocks.append(
            f"<untrusted_source_data evidence_id='{p['evidence_id']}' source_id='{p['source_id']}' "
            f"page='{p.get('page_number') or ''}' confidence='{p.get('extraction_confidence', 1.0)}'>\n"
            f"{p['passage_text'][:900]}\n"
            "</untrusted_source_data>"
        )

    user_msg = (
        f"Topic: {topic_title}\n"
        f"Available Sources ({len(sources)}): "
        + ", ".join(f"{s['source_id']} ({s['source_type']}, {s['retrieval_status']})" for s in sources)
        + "\n\nEvidence Passages:\n"
        + "\n".join(evidence_blocks)
    )

    resp = await llm.chat_completion(
        topic_id=topic_id,
        stage_name="research_dossier",
        messages=[
            {"role": "system", "content": prompt_spec.system_prompt},
            {"role": "user", "content": user_msg},
        ],
        topic_budget_usd=topic_budget_usd,
        max_tokens=prompt_spec.max_tokens,
        temperature=prompt_spec.temperature,
        json_mode=True,
    )
    return OpenRouterClient.parse_json_content(resp.content)
