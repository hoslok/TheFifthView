"""Deterministic direct quotation matcher against stored evidence passages."""

import re
import uuid
from app.models import VerificationFinding

QUOTE_PATTERN = re.compile(r'"([^"]{20,400})"')


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", text.lower())).strip()


def check_quotations(
    *,
    perspective_id: str,
    text: str,
    passages: list[dict],
) -> list[VerificationFinding]:
    findings: list[VerificationFinding] = []
    corpus = " ".join(_normalize(p.get("passage_text", "")) for p in passages)

    for quote in QUOTE_PATTERN.findall(text):
        norm_q = _normalize(quote)
        if len(norm_q) < 15:
            continue
        if norm_q not in corpus:
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_quote",
                    severity="critical",
                    explanation=f'Direct quotation not found in retrieved evidence passages: "{quote[:120]}"',
                    recommended_action="Verify exact wording against primary source or convert to paraphrase.",
                )
            )
    return findings
