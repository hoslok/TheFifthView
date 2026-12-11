"""Direct Exa Search and Contents API adapter for application-managed retrieval."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
import httpx

from app.config import StudioSettings
from app.db import get_connection
from app.models import SearchResultItem
from app.research.provider import ResearchProvider


@dataclass
class ExaContentResult:
    url: str
    title: str
    author: str
    published_date: str
    text: str
    highlights: list[str]


class ExaResearchProvider(ResearchProvider):
    """Calls POST /search and POST /contents on api.exa.ai and records costs in SQLite."""

    def __init__(self, settings: StudioSettings) -> None:
        self.settings = settings
        self.base_url = settings.exa_base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        if not self.settings.exa_api_key:
            raise RuntimeError("EXA_API_KEY is not configured.")
        return {
            "x-api-key": self.settings.exa_api_key,
            "Content-Type": "application/json",
        }

    def _record_exa_cost(self, topic_id: str, stage_name: str, cost_usd: float, tool: str) -> None:
        conn = get_connection(self.settings.studio_db_path)
        try:
            conn.execute(
                """
                INSERT INTO cost_ledger (
                    topic_id, stage_name, model_id, provider_tool,
                    search_requests, estimated_cost_usd, confirmed_cost_usd, created_at
                ) VALUES (?, ?, 'exa-api', ?, 1, ?, ?, ?)
                """,
                (
                    topic_id,
                    stage_name,
                    tool,
                    cost_usd,
                    cost_usd,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    async def search(
        self,
        *,
        topic_id: str,
        query: str,
        limit: int = 8,
        topic_budget_usd: float = 2.50,
    ) -> list[SearchResultItem]:
        payload = {
            "query": query,
            "type": self.settings.exa_search_type,
            "numResults": min(limit, 10),
            "contents": {
                "text": {"maxCharacters": 8000},
                "highlights": {"numSentences": 3},
            },
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(f"{self.base_url}/search", headers=self._headers(), json=payload)
            r.raise_for_status()
            data = r.json()

        cost = float(data.get("costDollars", {}).get("total", 0.007))
        self._record_exa_cost(topic_id, "exa_search", cost, "exa:/search")

        items: list[SearchResultItem] = []
        for res in data.get("results", []):
            url = str(res.get("url", "")).strip()
            if not url.startswith(("http://", "https://")):
                continue
            snippet = res.get("text") or " ".join(res.get("highlights", []))
            items.append(
                SearchResultItem(
                    url=url,
                    title=str(res.get("title") or url)[:250],
                    snippet=str(snippet)[:4000],
                    publisher="",
                    publication_date=str(res.get("publishedDate") or "")[:32],
                    query=query,
                    provider="exa:search",
                )
            )
        return items

    async def fetch_contents(
        self,
        *,
        topic_id: str,
        urls: list[str],
        max_characters: int = 12000,
    ) -> list[ExaContentResult]:
        if not urls:
            return []
        payload = {
            "urls": urls[:10],
            "text": {"maxCharacters": max_characters},
            "highlights": {"numSentences": 4},
        }
        async with httpx.AsyncClient(timeout=40.0) as client:
            r = await client.post(f"{self.base_url}/contents", headers=self._headers(), json=payload)
            r.raise_for_status()
            data = r.json()

        cost = float(data.get("costDollars", {}).get("total", len(urls) * 0.001))
        self._record_exa_cost(topic_id, "exa_contents", cost, "exa:/contents")

        out: list[ExaContentResult] = []
        for res in data.get("results", []):
            out.append(
                ExaContentResult(
                    url=str(res.get("url", "")),
                    title=str(res.get("title") or ""),
                    author=str(res.get("author") or ""),
                    published_date=str(res.get("publishedDate") or ""),
                    text=str(res.get("text") or ""),
                    highlights=list(res.get("highlights") or []),
                )
            )
        return out
