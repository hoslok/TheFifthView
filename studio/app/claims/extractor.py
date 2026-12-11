"""Independent post-generation atomic claim extractor."""

import uuid
from app.llm.openrouter import OpenRouterClient
from app.llm.prompt_loader import PromptSpec
from app.models import ExtractedClaim


async def extract_claims_from_text(
    *,
    topic_id: str,
    perspective_id: str,
    html_text: str,
    llm: OpenRouterClient,
    prompt_spec: PromptSpec,
    topic_budget_usd: float,
) -> list[ExtractedClaim]:
    resp = await llm.chat_completion(
        topic_id=topic_id,
        stage_name=f"claim_extract_{perspective_id}",
        messages=[
            {"role": "system", "content": prompt_spec.system_prompt},
            {
                "role": "user",
                "content": f"Perspective: {perspective_id}\n\nText to analyze:\n{html_text}",
            },
        ],
        topic_budget_usd=topic_budget_usd,
        max_tokens=prompt_spec.max_tokens,
        temperature=0.0,
        json_mode=True,
    )
    parsed = OpenRouterClient.parse_json_content(resp.content)
    claims: list[ExtractedClaim] = []
    for raw in parsed.get("claims", []):
        claims.append(
            ExtractedClaim(
                claim_id=str(raw.get("claim_id") or f"CLM-{uuid.uuid4().hex[:8]}"),
                perspective_id=perspective_id,
                original_sentence=str(raw.get("original_sentence", "")),
                claim_text=str(raw.get("claim_text", "")),
                claim_type=raw.get("claim_type", "current_factual_assertion"),
                materiality=raw.get("materiality", "medium"),
                cited_source_ids=list(raw.get("cited_source_ids", [])),
                relevant_date=raw.get("relevant_date"),
                numerical_value=raw.get("numerical_value"),
                numerical_unit=raw.get("numerical_unit"),
            )
        )
    return claims
