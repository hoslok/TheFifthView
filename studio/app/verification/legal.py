"""Deterministic temporal and Indian legal status verification."""

import re
import uuid
from app.models import VerificationFinding

# Superseded Indian criminal codes (effective July 1, 2024)
SUPERSEDED_LAWS = {
    "crpc 1973": "Replaced by Bharatiya Nagarik Suraksha Sanhita (BNSS), 2023 (effective July 1, 2024).",
    "ipc 1860": "Replaced by Bharatiya Nyaya Sanhita (BNS), 2023 (effective July 1, 2024).",
    "indian evidence act, 1872": "Replaced by Bharatiya Sakshya Adhiniyam (BSA), 2023 (effective July 1, 2024).",
}

PROPOSED_AS_LAW_PATTERN = re.compile(
    r"\b(?:draft|proposed)\s+[A-Z][A-Za-z\s]{3,40}Bill\b[^.]{0,60}\b(?:is now|is currently)\s+(?:binding|enacted|in force|federal law)",
    re.IGNORECASE,
)


def check_legal_and_temporal(
    *,
    perspective_id: str,
    text: str,
) -> list[VerificationFinding]:
    findings: list[VerificationFinding] = []
    lower = text.lower()

    for old_law, note in SUPERSEDED_LAWS.items():
        if old_law in lower and ("currently governed" in lower or "exclusively by" in lower):
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_legal",
                    severity="high",
                    explanation=f"Potentially outdated legal reference to '{old_law}'. {note}",
                    recommended_action="Clarify whether referring to historical cases or current statutory regime.",
                )
            )

    for m in PROPOSED_AS_LAW_PATTERN.finditer(text):
        findings.append(
            VerificationFinding(
                finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                perspective_id=perspective_id,
                check_source="deterministic_legal",
                severity="critical",
                explanation=f"Draft or proposed Bill described as binding/enacted law: '{m.group(0)}'",
                recommended_action="Distinguish proposed/draft legislation from enacted statutes in force.",
            )
        )

    return findings
