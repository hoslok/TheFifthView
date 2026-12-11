"""Cross-perspective factual consistency checker across background and 5 perspectives."""

import uuid
from app.llm.openrouter import OpenRouterClient
from app.llm.prompt_loader import PromptSpec
from app.models import VerificationFinding


async def check_cross_perspective_consistency(
    *,
    topic_id: str,
    shared_background: dict,
    perspectives: dict,
    llm: OpenRouterClient,
    prompt_spec: PromptSpec,
    topic_budget_usd: float,
) -> list[VerificationFinding]:
    summary_payload = {
        "shared_background": shared_background,
        "perspectives": {
            k: {"headline": v.get("headline", ""), "body_html": v.get("body_html", "")[:2500]}
            for k, v in perspectives.items()
        },
    }

    resp = await llm.chat_completion(
        topic_id=topic_id,
        stage_name="cross_perspective_check",
        messages=[
            {"role": "system", "content": prompt_spec.system_prompt},
            {"role": "user", "content": f"Check factual consistency across sections:\n{summary_payload}"},
        ],
        model=llm.settings.openrouter_verifier_model,
        topic_budget_usd=topic_budget_usd,
        max_tokens=2048,
        temperature=0.0,
        json_mode=True,
    )
    parsed = OpenRouterClient.parse_json_content(resp.content)
    findings: list[VerificationFinding] = []
    for item in parsed.get("inconsistencies", []):
        findings.append(
            VerificationFinding(
                finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                perspective_id=str(item.get("perspectives_involved", "cross_perspective")),
                check_source="cross_perspective",
                severity=item.get("severity", "high"),
                explanation=str(item.get("explanation", "")),
                recommended_action=str(item.get("recommended_action", "Reconcile factual record across perspectives.")),
            )
        )
    return findings
