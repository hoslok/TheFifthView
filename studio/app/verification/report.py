"""Human review verification report aggregator."""

from app.db import get_connection


def get_review_report(db_path: str, topic_id: str) -> dict:
    conn = get_connection(db_path)
    try:
        claims = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM factual_claims WHERE topic_id = ? ORDER BY perspective_id, claim_id",
                (topic_id,),
            ).fetchall()
        ]
        findings = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM verification_findings WHERE topic_id = ? ORDER BY severity, status",
                (topic_id,),
            ).fetchall()
        ]
        sources = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM sources WHERE topic_id = ? ORDER BY source_id",
                (topic_id,),
            ).fetchall()
        ]
        counts = {
            "supported": sum(1 for c in claims if c["verification_status"] == "supported"),
            "contradicted": sum(1 for c in claims if c["verification_status"] == "contradicted"),
            "unresolved": sum(
                1
                for c in claims
                if c["verification_status"] in ("pending", "insufficient_evidence", "partially_supported", "outdated", "misleading_context")
            ),
            "non_factual": sum(1 for c in claims if c["verification_status"] in ("opinion", "conditional")),
            "critical_open": sum(1 for f in findings if f["status"] == "open" and f["severity"] == "critical"),
            "high_open": sum(1 for f in findings if f["status"] == "open" and f["severity"] == "high"),
        }
        return {"claims": claims, "findings": findings, "sources": sources, "counts": counts}
    finally:
        conn.close()
