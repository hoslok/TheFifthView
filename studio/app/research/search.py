"""Optional OpenRouter-managed web_search and web_fetch adapter for supplementary research."""

from app.llm.openrouter import OpenRouterClient
from app.models import SearchResultItem
from app.research.provider import ResearchProvider


class OpenRouterWebSearchProvider(ResearchProvider):
    def __init__(self, llm: OpenRouterClient, engine: str = "auto") -> None:
        self.llm = llm
        self.engine = engine

    async def search(
        self,
        *,
        topic_id: str,
        query: str,
        limit: int = 8,
        topic_budget_usd: float = 2.50,
    ) -> list[SearchResultItem]:
        tool_spec: dict = {"type": "openrouter:web_search"}
        if self.engine and self.engine != "auto":
            tool_spec["engine"] = self.engine

        prompt = (
            f"Search for up to {limit} authoritative, primary, or reputable sources on: {query}\n"
            "Prefer Indian constitutional texts, India Code, RBI, Election Commission, Supreme Court, "
            "parliamentary records, peer-reviewed studies, and established think tanks.\n"
            'Return JSON: {"results": [{"url": "...", "title": "...", "publisher": "...", "publication_date": "...", "snippet": "..."}]}'
        )
        resp = await self.llm.chat_completion(
            topic_id=topic_id,
            stage_name="research_search_openrouter",
            messages=[
                {
                    "role": "system",
                    "content": "You are a research discovery assistant. Return only valid JSON with real URLs from search results.",
                },
                {"role": "user", "content": prompt},
            ],
            topic_budget_usd=topic_budget_usd,
            max_tokens=2048,
            temperature=0.0,
            json_mode=True,
            tools=[tool_spec],
        )

        parsed = OpenRouterClient.parse_json_content(resp.content)
        items: list[SearchResultItem] = []
        for raw in parsed.get("results", [])[:limit]:
            url = str(raw.get("url", "")).strip()
            if not url.startswith(("http://", "https://")):
                continue
            items.append(
                SearchResultItem(
                    url=url,
                    title=str(raw.get("title", url))[:250],
                    snippet=str(raw.get("snippet", ""))[:1000],
                    publisher=str(raw.get("publisher", ""))[:120],
                    publication_date=str(raw.get("publication_date", ""))[:32],
                    query=query,
                    provider="openrouter:web_search",
                )
            )
        return items

    async def supplementary_web_fetch(
        self,
        *,
        topic_id: str,
        url: str,
        topic_budget_usd: float = 2.50,
    ) -> dict:
        """
        Optional OpenRouter-managed web_fetch for supplementary inspection when local fetch is blocked.
        Note: Does not guarantee raw verbatim document storage; treated as partial_document.
        """
        resp = await self.llm.chat_completion(
            topic_id=topic_id,
            stage_name="research_fetch_openrouter",
            messages=[
                {
                    "role": "system",
                    "content": "Extract key factual passages and metadata from the URL. Return JSON: {\"title\": \"...\", \"passages\": [\"...\"]}",
                },
                {"role": "user", "content": f"Fetch and extract key factual passages from: {url}"},
            ],
            topic_budget_usd=topic_budget_usd,
            max_tokens=2048,
            temperature=0.0,
            json_mode=True,
            tools=[{"type": "openrouter:web_fetch"}],
        )
        data = OpenRouterClient.parse_json_content(resp.content)
        data["retrieval_status"] = "partial_document"
        return data
