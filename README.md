# The Fifth View

**One issue. Five perspectives.**

The Fifth View is an independent, AI-assisted Indian political, economic, and public policy analysis publication. Every topic has one canonical URL presenting a shared factual background alongside five distinct ideological perspectives: **Far Left**, **Centre Left**, **Centre**, **Centre Right**, and **Far Right**.

## Architecture

1. **`wordpress/theme/fifth-view/`**: Custom lightweight classic/hybrid WordPress theme (`fifth-view`).
2. **`wordpress/plugin/fifth-view-core/`**: Self-contained WordPress plugin managing the five-perspective data model, revisions, REST API, publication gate, and ad slots.
3. **`studio/`**: Private, locally running Python/FastAPI + SQLite editorial application that conducts bounded internet research, evidence extraction, 5-perspective drafting, claim-level verification, and WordPress draft export.
4. **`shared/`**: Canonical JSON Schema (`article_package.v1.schema.json`) and development/test fixtures.

## Quickstart (Windows)

### 1. Local Studio
```powershell
cd studio
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example ..\.env
# Edit ..\.env with your OPENROUTER_API_KEY
..\scripts\run-studio.ps1
```
Open `http://127.0.0.1:8420` in your browser.

### 2. Packaging WordPress Deliverables
```powershell
.\scripts\build-wp-zips.ps1
```
Outputs `dist/fifth-view-theme.zip` and `dist/fifth-view-core.zip`.

## Documentation
- [Architecture & Decisions](docs/DECISIONS.md)
- [Content Schema](docs/CONTENT_SCHEMA.md)
- [DreamHost Deployment](docs/DEPLOYMENT.md)
- [Legal & Policy Checklist](docs/LEGAL_COMPLIANCE.md)
- [Implementation Progress](docs/PROGRESS.md)
