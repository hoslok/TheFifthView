"""Interchangeable ResearchProvider interface."""

from abc import ABC, abstractmethod
from app.models import SearchResultItem


class ResearchProvider(ABC):
    """Abstract interface separating search discovery from article generation."""

    @abstractmethod
    async def search(
        self,
        *,
        topic_id: str,
        query: str,
        limit: int = 8,
        topic_budget_usd: float = 2.50,
    ) -> list[SearchResultItem]:
        """Discover candidate URLs and snippets for a query."""
