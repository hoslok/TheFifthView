"""Deterministic numerical, arithmetic, percentage-point, and PDF table checks."""

import re
import uuid
from app.models import VerificationFinding

# Detects patterns like "from 10% to 12% is a 2% increase" (should be 2 percentage points)
PCT_CHANGE_PATTERN = re.compile(
    r"from\s+(\d+(?:\.\d+)?)%\s+to\s+(\d+(?:\.\d+)?)%[^.]{0,60}?\b(\d+(?:\.\d+)?)%\s+(increase|decrease|rise|drop|fall)",
    re.IGNORECASE,
)

ADDITION_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:crore|lakh|million|billion)?\s*(?:and|\+)\s*(\d+(?:\.\d+)?)\s*(?:crore|lakh|million|billion)?\s*(?:equal|equals|total|totalling|=)\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def check_numerical_consistency(
    *,
    perspective_id: str,
    text: str,
    passages: list[dict],
) -> list[VerificationFinding]:
    findings: list[VerificationFinding] = []

    for m in PCT_CHANGE_PATTERN.finditer(text):
        v1, v2, stated = float(m.group(1)), float(m.group(2)), float(m.group(3))
        diff = abs(v2 - v1)
        if abs(diff - stated) < 0.05 and v1 > 0:
            rel_pct = (diff / v1) * 100.0
            if abs(rel_pct - stated) > 1.0:
                findings.append(
                    VerificationFinding(
                        finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                        perspective_id=perspective_id,
                        check_source="deterministic_math",
                        severity="medium",
                        explanation=(
                            f"Possible percentage vs. percentage-point confusion: change from {v1}% to {v2}% "
                            f"is {diff:.2f} percentage points (a {rel_pct:.1f}% relative change), not {stated}%."
                        ),
                        recommended_action="Clarify as 'percentage points' or state the relative percentage change.",
                    )
                )

    for m in ADDITION_PATTERN.finditer(text):
        a, b, total = float(m.group(1)), float(m.group(2)), float(m.group(3))
        if abs((a + b) - total) > 0.01:
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_math",
                    severity="high",
                    explanation=f"Arithmetic mismatch: {a} + {b} = {a + b}, but text states {total}.",
                    recommended_action="Correct the arithmetic total.",
                )
            )

    # Flag low-confidence PDF tables in evidence
    for p in passages:
        if p.get("extraction_confidence", 1.0) < 0.5 and "[PDF Table" in p.get("passage_text", ""):
            findings.append(
                VerificationFinding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8]}",
                    perspective_id=perspective_id,
                    check_source="deterministic_math",
                    severity="high",
                    explanation=f"Evidence {p.get('evidence_id')} is a low-confidence PDF table (confidence {p.get('extraction_confidence')}); manual verification required.",
                    recommended_action="Inspect original PDF table before relying on figures.",
                )
            )

    return findings
