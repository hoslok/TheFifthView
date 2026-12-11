"""Semantic claim-level verification against retrieved SQLite evidence passages."""

from datetime import datetime, timezone
import uuid

from app.db import get_connection
from app.evidence.retrieval import search_passages
from app.llm.openrouter import OpenRouterClient
from app.llm.prompt_loader import PromptSpec
from app.models import ExtractedClaim, VerificationFinding, VerificationResult


async def verify_claim_semantically(
    *,
    db_path: str,
    topic_id: str,
    claim: ExtractedClaim,
    llm: OpenRouterClient,
    prompt_spec: PromptSpec,
    topic_budget_usd: float,
) -> tuple[VerificationResult, list[VerificationFinding]]:
    if claim.claim_type in ("normative_judgment", "ideological_argument", "policy_recommendation"):
        res = VerificationResult(
            claim_id=claim.claim_id,
            verdict="opinion",
            explanation="Normative or ideological argument; not an empirical factual assertion.",
        )
        return res, []

    passages = search_passages(db_path, topic_id, claim.claim_text, limit=6)
    if not passages:
        res = VerificationResult(
            claim_id=claim.claim_id,
            verdict="insufficient_evidence",
            explanation="No matching evidence passages found in local repository.",
            recommended_action="Run targeted verification research or remove/qualify assertion.",
        )
        finding = VerificationFinding(
            finding_id=f"FND-{uuid.uuid4().hex[:8]}",
            claim_id=claim.claim_id,
            perspective_id=claim.perspective_id,
            check_source="semantic_verifier",
            severity="high" if claim.materiality in ("critical", "high") else "medium",
            explanation=res.explanation,
            recommended_action=res.recommended_action,
        )
        return res, [finding]

    ev_text = "\n".join(
        f"<untrusted_source_data evidence_id='{p['evidence_id']}' retrieval='{p['retrieval_status']}'>\n"
        f"{p['passage_text'][:700]}\n</untrusted_source_data>"
        for p in passages
    )

    resp = await llm.chat_completion(
        topic_id=topic_id,
        stage_name="semantic_verify",
        messages=[
            {"role": "system", "content": prompt_spec.system_prompt},
            {
                "role": "user",
                "content": (
                    f"Claim ({claim.claim_type}): {claim.claim_text}\n"
                    f"Original sentence: {claim.original_sentence}\n\n"
                    f"Evidence Passages:\n{ev_text}"
                ),
            },
        ],
        model=llm.settings.openrouter_verifier_model,
        topic_budget_usd=topic_budget_usd,
        max_tokens=1500,
        temperature=0.0,
        json_mode=True,
    )
    data = OpenRouterClient.parse_json_content(resp.content)
    verdict = data.get("verdict", "insufficient_evidence")
    res = VerificationResult(
        claim_id=claim.claim_id,
        verdict=verdict,
        relevant_evidence_ids=list(data.get("relevant_evidence_ids", [])),
        explanation=str(data.get("explanation", "")),
        contradictory_evidence=str(data.get("contradictory_evidence", "")),
        missing_context=str(data.get("missing_context", "")),
        required_qualification=str(data.get("required_qualification", "")),
        recommended_action=str(data.get("recommended_action", "")),
    )

    # Persist claim status & evidence link
    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE factual_claims SET verification_status = ? WHERE claim_id = ?",
            (verdict, claim.claim_id),
        )
        for ev_id in res.relevant_evidence_ids:
            conn.execute(
                """
                INSERT INTO claim_evidence (claim_id, evidence_id, relationship, explanation, verifier_model, verified_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    claim.claim_id,
                    ev_id,
                    "contradicts" if verdict == "contradicted" else "directly_supports",
                    res.explanation,
                    resp.model,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    findings: list[VerificationFinding] = []
    if verdict in ("contradicted", "incorrect_attribution"):
        findings.append(
            VerificationFinding(
                finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                claim_id=claim.claim_id,
                perspective_id=claim.perspective_id,
                check_source="semantic_verifier",
                severity="critical",
                explanation=res.explanation,
                recommended_action=res.recommended_action or "Correct or remove contradicted claim.",
            )
        )
    elif verdict in ("insufficient_evidence", "outdated", "misleading_context", "partially_supported"):
        findings.append(
            VerificationFinding(
                finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                claim_id=claim.claim_id,
                perspective_id=claim.perspective_id,
                check_source="semantic_verifier",
                severity="high" if verdict == "outdated" else "medium",
                explanation=res.explanation,
                recommended_action=res.recommended_action or "Add qualification or supporting evidence.",
            )
        )

    return res, findings
