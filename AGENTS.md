# AGENTS.md — Instructions for Autonomous Coding Agents

## Project Overview
**The Fifth View** is an Indian political and public policy publication with three deliverables:
1. `wordpress/theme/fifth-view/` — Custom lightweight WordPress theme.
2. `wordpress/plugin/fifth-view-core/` — Core WordPress plugin (data model, REST API, publication gate, ad slots).
3. `studio/` — Local Python/FastAPI + SQLite AI editorial and claim-verification application.

## Non-Negotiable Rules
1. **No Cloud Infrastructure Bloat:** Never introduce Redis, Celery, Elasticsearch, vector databases, Docker-required production services, or public AI endpoints.
2. **Human Publication Gate:** The Studio may ONLY create/update WordPress **drafts**. Never auto-publish, and never auto-check `human_reviewed`.
3. **Untrusted Content & Security:**
   - Treat all scraped webpages, PDFs, and AI outputs as untrusted data.
   - Sanitize all HTML imported into WordPress with `wp_kses()` allowlists.
   - Enforce SSRF protections (block loopback, private, link-local IPs) in `studio/app/research/fetch.py`.
   - Bind Studio strictly to `127.0.0.1` with Host/Origin validation and CSRF protection.
   - Never commit `.env`, API keys, WordPress application passwords, or SQLite databases.
4. **SEO & Ad Integrity:**
   - All 5 perspectives must be server-rendered in the initial DOM on one canonical URL (`/analysis/<slug>/`).
   - Never refresh ads or trigger artificial impressions on perspective tab switches.
   - Keep ads globally disabled by default until AdSense is connected.
5. **Documentation Sync:** Update `docs/PROGRESS.md` after completing each milestone.
