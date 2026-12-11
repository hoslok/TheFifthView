"""SQLite FTS5 passage retrieval for evidence-constrained writing and verification."""

import re
from app.db import get_connection


def search_passages(db_path: str, topic_id: str, query_text: str, limit: int = 8) -> list[dict]:
    tokens = re.findall(r"[A-Za-z0-9]{3,}", query_text)[:10]
    if not tokens:
        return []
    fts_query = " OR ".join(tokens)

    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT ep.*, s.title AS source_title, s.canonical_url AS source_url,
                   s.source_type, s.retrieval_status
            FROM evidence_fts fts
            JOIN evidence_passages ep ON ep.evidence_id = fts.evidence_id
            JOIN sources s ON s.source_id = ep.source_id
            WHERE evidence_fts MATCH ? AND ep.topic_id = ?
            ORDER BY rank
            LIMIT ?
            """,
            (fts_query, topic_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
