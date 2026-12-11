"""OpenRouter API adapter with budget enforcement, retries, and cost tracking."""

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.config import StudioSettings
from app.db import get_connection


class BudgetExceededError(RuntimeError):
    """Raised when a topic or monthly AI budget cap is reached."""


@dataclass
class LLMResponse:
    content: str
    model: str
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    search_requests: int
    estimated_cost_usd: float
    confirmed_cost_usd: Optional[float]
    raw: dict[str, Any]


# Fallback rate table (USD per 1M tokens) when OpenRouter does not return usage.cost.
DEFAULT_RATES_PER_M = {
    "amazon/ergo-1.0": (1.00, 3.00),
}


class OpenRouterClient:
    def __init__(self, settings: StudioSettings) -> None:
        self.settings = settings
        self.base_url = settings.openrouter_base_url.rstrip("/")

    def get_topic_spend(self, topic_id: str) -> float:
        conn = get_connection(self.settings.studio_db_path)
        try:
            row = conn.execute(
                "SELECT COALESCE(SUM(COALESCE(confirmed_cost_usd, estimated_cost_usd)), 0.0) AS total "
                "FROM cost_ledger WHERE topic_id = ?",
                (topic_id,),
            ).fetchone()
            return float(row["total"]) if row else 0.0
        finally:
            conn.close()

    def get_monthly_spend(self) -> float:
        month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")
        conn = get_connection(self.settings.studio_db_path)
        try:
            row = conn.execute(
                "SELECT COALESCE(SUM(COALESCE(confirmed_cost_usd, estimated_cost_usd)), 0.0) AS total "
                "FROM cost_ledger WHERE created_at LIKE ?",
                (f"{month_prefix}%",),
            ).fetchone()
            return float(row["total"]) if row else 0.0
        finally:
            conn.close()

    def check_budget(self, topic_id: str, topic_limit: float) -> None:
        if self.get_topic_spend(topic_id) >= topic_limit:
            raise BudgetExceededError(f"Topic {topic_id} reached budget cap ${topic_limit:.2f}")
        if self.get_monthly_spend() >= self.settings.monthly_budget_limit_usd:
            raise BudgetExceededError(
                f"Monthly budget cap ${self.settings.monthly_budget_limit_usd:.2f} reached"
            )

    def _record_cost(
        self,
        topic_id: str,
        stage_name: str,
        resp: LLMResponse,
        provider_tool: str = "",
    ) -> None:
        conn = get_connection(self.settings.studio_db_path)
        try:
            conn.execute(
                """
                INSERT INTO cost_ledger (
                    topic_id, stage_name, model_id, provider_tool,
                    input_tokens, output_tokens, reasoning_tokens,
                    search_requests, estimated_cost_usd, confirmed_cost_usd, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    stage_name,
                    resp.model,
                    provider_tool,
                    resp.input_tokens,
                    resp.output_tokens,
                    resp.reasoning_tokens,
                    resp.search_requests,
                    resp.estimated_cost_usd,
                    resp.confirmed_cost_usd,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _estimate_cost(model: str, in_tok: int, out_tok: int, searches: int) -> float:
        in_rate, out_rate = DEFAULT_RATES_PER_M.get(model, (1.00, 3.00))
        token_cost = (in_tok / 1_000_000.0) * in_rate + (out_tok / 1_000_000.0) * out_rate
        search_cost = searches * 0.007
        return round(token_cost + search_cost, 6)

    async def chat_completion(
        self,
        *,
        topic_id: str,
        stage_name: str,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        topic_budget_usd: float = 2.50,
        max_tokens: int = 4096,
        temperature: float = 0.2,
        json_mode: bool = True,
        tools: Optional[list[dict[str, Any]]] = None,
    ) -> LLMResponse:
        self.check_budget(topic_id, topic_budget_usd)

        if not self.settings.openrouter_api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not configured.")

        chosen_model = model or self.settings.openrouter_default_model
        payload: dict[str, Any] = {
            "model": chosen_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        if tools:
            payload["tools"] = tools

        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://thefifthview.in",
            "X-Title": "The Fifth View Studio",
        }

        last_err: Optional[Exception] = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    r = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                if r.status_code in (429, 500, 502, 503, 504):
                    await asyncio.sleep(2 ** (attempt + 1))
                    continue
                r.raise_for_status()
                data = r.json()
                choice = data["choices"][0]["message"]
                usage = data.get("usage", {})
                in_tok = int(usage.get("prompt_tokens", 0))
                out_tok = int(usage.get("completion_tokens", 0))
                reason_tok = int(usage.get("reasoning_tokens", 0))
                confirmed = usage.get("cost")
                searches = 1 if tools else 0
                est = self._estimate_cost(chosen_model, in_tok, out_tok, searches)
                resp = LLMResponse(
                    content=choice.get("content") or "",
                    model=data.get("model", chosen_model),
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    reasoning_tokens=reason_tok,
                    search_requests=searches,
                    estimated_cost_usd=est,
                    confirmed_cost_usd=float(confirmed) if confirmed is not None else None,
                    raw=data,
                )
                self._record_cost(
                    topic_id,
                    stage_name,
                    resp,
                    provider_tool="openrouter:web_search" if tools else "",
                )
                return resp
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(2 ** attempt)

        raise RuntimeError(f"OpenRouter request failed after retries: {last_err}")

    @staticmethod
    def parse_json_content(text: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        return json.loads(cleaned)
