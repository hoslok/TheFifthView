"""SQLite persistence for sources, evidence passages, claims, and findings."""

from typing import Optional
from app.db import get_connection
from app.models import EvidencePassage, ExtractedClaim, SourceRecord, VerificationFinding


class EvidenceRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def save_source(self, topic_id: str, src: SourceRecord) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO sources (
                    source_id, topic_id, original_url, canonical_url, title, publisher,
                    author, publication_date, source_type, retrieval_status,
                    retrieval_timestamp, content_hash, extraction_method,
                    syndication_group_id, limitations
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    src.source_id,
                    topic_id,
                    src.original_url,
                    src.canonical_url,
                    src.title,
                    src.publisher,
                    src.author,
                    src.publication_date,
                    src.source_type,
                    src.retrieval_status,
                    src.retrieval_timestamp,
                    src.content_hash,
                    src.extraction_method,
                    src.syndication_group_id,
                    src.limitations,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_passage(self, topic_id: str, p: EvidencePassage) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO evidence_passages (
                    evidence_id, source_id, topic_id, passage_text, section_heading,
                    page_number, document_location, extraction_confidence, passage_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p.evidence_id,
                    p.source_id,
                    topic_id,
                    p.passage_text,
                    p.section_heading,
                    p.page_number,
                    p.document_location,
                    p.extraction_confidence,
                    p.passage_hash,
                ),
            )
            conn.execute("DELETE FROM evidence_fts WHERE evidence_id = ?", (p.evidence_id,))
            conn.execute(
                "INSERT INTO evidence_fts (evidence_id, topic_id, passage_text, section_heading) VALUES (?, ?, ?, ?)",
                (p.evidence_id, topic_id, p.passage_text, p.section_heading),
            )
            conn.commit()
        finally:
            conn.close()

    def list_sources(self, topic_id: str) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM sources WHERE topic_id = ? ORDER BY source_id ASC",
                (topic_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_passages(self, topic_id: str, source_id: Optional[str] = None) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            if source_id:
                rows = conn.execute(
                    "SELECT * FROM evidence_passages WHERE topic_id = ? AND source_id = ?",
                    (topic_id, source_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM evidence_passages WHERE topic_id = ?",
                    (topic_id,),
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def save_claim(self, topic_id: str, c: ExtractedClaim, status: str = "pending") -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO factual_claims (
                    claim_id, topic_id, perspective_id, original_sentence, claim_text,
                    claim_type, materiality, relevant_date, numerical_value,
                    numerical_unit, verification_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c.claim_id,
                    topic_id,
                    c.perspective_id,
                    c.original_sentence,
                    c.claim_text,
                    c.claim_type,
                    c.materiality,
                    c.relevant_date,
                    c.numerical_value,
                    c.numerical_unit,
                    status,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_finding(self, topic_id: str, f: VerificationFinding) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO verification_findings (
                    finding_id, topic_id, claim_id, perspective_id, check_source,
                    severity, status, explanation, recommended_action
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f.finding_id,
                    topic_id,
                    f.claim_id,
                    f.perspective_id,
                    f.check_source,
                    f.severity,
                    f.status,
                    f.explanation,
                    f.recommended_action,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_findings(self, topic_id: str) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM verification_findings WHERE topic_id = ? ORDER BY severity ASC",
                (topic_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
