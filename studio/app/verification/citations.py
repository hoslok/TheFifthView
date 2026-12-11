"""Deterministic citation integrity and snippet-only overclaim validator."""

import re
import uuid
from app.models import VerificationFinding

CITE_PATTERN = re.compile(r"\[cite:([A-Za-z0-9_-]+)\]")


def check_citations(
    *,
    perspective_id: str,
    html_text: str,
    sources_by_id: dict[str, dict],
) -> list[VerificationFinding]:
    findings: list[VerificationFinding] = []
    found_ids = CITE_PATTERN.findall(html_text)

    for sid in found_ids:
        if sid not in sources_by_id:
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_citation",
                    severity="critical",
                    explanation=f"Fabricated or missing source ID referenced: [cite:{sid}]",
                    recommended_action="Remove citation or replace with verified source ID from dossier.",
                )
            )
            continue

        src = sources_by_id[sid]
        url = src.get("original_url") or src.get("url") or ""
        if not url.startswith(("http://", "https://")):
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_citation",
                    severity="high",
                    explanation=f"Source {sid} has invalid URL scheme: {url}",
                    recommended_action="Verify and fix source URL.",
                )
            )

        if src.get("retrieval_status") == "snippet_only":
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_citation",
                    severity="medium",
                    explanation=f"Source {sid} was retrieved as snippet_only; full document was not verified.",
                    recommended_action="Retrieve full document or qualify statement.",
                )
            )

    return findings
