"""Studio-side publication gate preventing export of Critical-unresolved articles."""

from app.evidence.repository import EvidenceRepository
from app.models import VerificationSummary


def evaluate_studio_gate(repo: EvidenceRepository, topic_id: str, cutoff_date: str) -> VerificationSummary:
    findings = repo.list_findings(topic_id)
    open_findings = [f for f in findings if f["status"] == "open"]

    crit = sum(1 for f in open_findings if f["severity"] == "critical")
    high = sum(1 for f in open_findings if f["severity"] == "high")
    med = sum(1 for f in open_findings if f["severity"] == "medium")

    return VerificationSummary(
        critical_unresolved=crit,
        high_unresolved=high,
        medium_unresolved=med,
        supported_claims=0,
        gate_passed=(crit == 0 and high == 0),
        cutoff_date=cutoff_date,
        notes="Automated checks complete; human review required in Studio and WordPress before publishing.",
    )
