"""SQLite database initialization, WAL mode, and FTS5 evidence index."""

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS topics (
    topic_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    working_headline TEXT,
    instructions TEXT,
    scope_geography TEXT DEFAULT 'India',
    scope_period TEXT,
    max_budget_usd REAL DEFAULT 2.50,
    status TEXT NOT NULL DEFAULT 'pending',
    current_stage TEXT,
    wp_post_id INTEGER,
    wp_external_id TEXT UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id TEXT PRIMARY KEY,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    stage_name TEXT NOT NULL,
    status TEXT NOT NULL,
    prompt_version TEXT,
    model_id TEXT,
    output_json TEXT,
    error_message TEXT,
    started_at TEXT,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    original_url TEXT NOT NULL,
    canonical_url TEXT,
    title TEXT,
    publisher TEXT,
    author TEXT,
    publication_date TEXT,
    source_type TEXT NOT NULL,
    retrieval_status TEXT NOT NULL,
    retrieval_timestamp TEXT NOT NULL,
    content_hash TEXT,
    extraction_method TEXT,
    syndication_group_id TEXT,
    limitations TEXT
);

CREATE TABLE IF NOT EXISTS evidence_passages (
    evidence_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    passage_text TEXT NOT NULL,
    section_heading TEXT,
    page_number INTEGER,
    document_location TEXT,
    extraction_confidence REAL DEFAULT 1.0,
    passage_hash TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS evidence_fts USING fts5(
    evidence_id UNINDEXED,
    topic_id UNINDEXED,
    passage_text,
    section_heading
);

CREATE TABLE IF NOT EXISTS factual_claims (
    claim_id TEXT PRIMARY KEY,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    perspective_id TEXT NOT NULL,
    section_index INTEGER DEFAULT 0,
    original_sentence TEXT NOT NULL,
    claim_text TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    materiality TEXT NOT NULL,
    relevant_date TEXT,
    numerical_value REAL,
    numerical_unit TEXT,
    verification_status TEXT NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS claim_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES factual_claims(claim_id) ON DELETE CASCADE,
    evidence_id TEXT NOT NULL REFERENCES evidence_passages(evidence_id) ON DELETE CASCADE,
    relationship TEXT NOT NULL,
    explanation TEXT NOT NULL,
    verifier_model TEXT NOT NULL,
    verified_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verification_findings (
    finding_id TEXT PRIMARY KEY,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    claim_id TEXT REFERENCES factual_claims(claim_id) ON DELETE CASCADE,
    perspective_id TEXT NOT NULL,
    check_source TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    explanation TEXT NOT NULL,
    recommended_action TEXT,
    human_note TEXT,
    reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS cost_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id TEXT NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    stage_name TEXT NOT NULL,
    model_id TEXT,
    provider_tool TEXT,
    input_tokens INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    reasoning_tokens INTEGER DEFAULT 0,
    search_requests INTEGER DEFAULT 0,
    estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
    confirmed_cost_usd REAL,
    created_at TEXT NOT NULL
);
"""


def get_connection(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: str) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
