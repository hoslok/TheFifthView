# Research Provider Architecture & Controlled Evaluation

## Why Application-Managed Retrieval Is Primary
OpenRouter's `openrouter:web_search` and `openrouter:web_fetch` server tools execute inside the model's context window and do not guarantee raw, page-indexed source documents for deterministic quotation matching or PDF table alignment checks. Therefore:

1. **Primary Discovery & Contents (`studio/app/research/exa.py`):** Direct Exa `/search` and `/contents` API adapter returning structured URLs, publication dates, text, and highlights, billed transparently in `cost_ledger`.
2. **Local Document Retrieval (`studio/app/research/fetch.py`, `extract.py`):** SSRF-hardened `httpx` downloader + `trafilatura` (HTML) + `PyMuPDF` & `pdfplumber` (PDF pages & tables) storing raw passages in SQLite (`evidence_passages` + `evidence_fts`).
3. **Optional Supplementary Adapter (`studio/app/research/search.py`):** `openrouter:web_search` and `openrouter:web_fetch` (marked `partial_document` unless locally verified).
4. **Controlled OpenRouter Function Calling (`studio/app/llm/tool_runner.py`):** Models can invoke only allowlisted tools (`search_web`, `fetch_source`, `lookup_evidence`, `calculate_deterministic`) with Pydantic argument validation, AST-only math, max 8 iterations, and `<untrusted_source_data>` delimiters.

## Running the 3-Topic Evaluation
```powershell
cd studio
# Offline dry-run check
.\.venv\Scripts\python.exe scripts\run_eval.py

# Live evaluation (requires OPENROUTER_API_KEY and optionally EXA_API_KEY in .env)
.\.venv\Scripts\python.exe scripts\run_eval.py --live
```

### Evaluation Topics & Metrics Covered
1. *India's Post-2026 Delimitation Debate* (Constitutional Law & Federalism)
2. *Uniform Civil Code and Personal Laws in India* (Law, Rights & Society)
3. *Sixteenth Finance Commission and Vertical Fiscal Devolution* (Economics & Public Finance)

Each run records: sources discovered, full-document vs. snippet ratio, government/PDF/table extraction counts, claims extracted, unsupported/flagged claims, critical findings, schema validity, and actual USD expenditure.
