"""Controlled OpenRouter function-calling loop with strict allowlists, Pydantic validation, and AST math."""

import ast
import json
import operator
from typing import Any, Callable, Awaitable, Optional
from pydantic import BaseModel, Field, ValidationError

from app.evidence.retrieval import search_passages
from app.llm.openrouter import OpenRouterClient
from app.research.extract import extract_html_passages, extract_pdf_passages
from app.research.fetch import UnsafeURLError, safe_fetch
from app.research.provider import ResearchProvider


ALLOWED_TOOLS = {
    "search_web",
    "fetch_source",
    "lookup_evidence",
    "calculate_deterministic",
}


class SearchWebArgs(BaseModel):
    query: str = Field(min_length=3, max_length=200)
    limit: int = Field(default=5, ge=1, le=10)


class FetchSourceArgs(BaseModel):
    url: str = Field(pattern=r"^https?://.+", max_length=500)


class LookupEvidenceArgs(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    limit: int = Field(default=5, ge=1, le=10)


class CalculateArgs(BaseModel):
    expression: str = Field(min_length=1, max_length=120)


_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def safe_eval_math(expr: str) -> float:
    """Safely evaluate basic arithmetic expressions using AST without eval()."""
    node = ast.parse(expr.strip(), mode="eval").body

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_eval(n.left), _eval(n.right))
        raise ValueError(f"Disallowed expression node: {type(n).__name__}")

    return _eval(node)


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search for Indian policy sources using the configured application-managed search provider.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_source",
            "description": "Fetch and extract text from a public http/https HTML or PDF URL (SSRF-protected).",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_evidence",
            "description": "Query the local SQLite FTS5 evidence repository for previously retrieved passages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_deterministic",
            "description": "Evaluate arithmetic expressions deterministically (e.g. '(12 - 10) / 10 * 100').",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
]


class ControlledToolRunner:
    """Executes bounded OpenRouter function-calling loops with strict allowlists and validation."""

    def __init__(
        self,
        *,
        llm: OpenRouterClient,
        db_path: str,
        research_provider: Optional[ResearchProvider] = None,
        max_iterations: int = 8,
    ) -> None:
        self.llm = llm
        self.db_path = db_path
        self.research = research_provider
        self.max_iterations = max_iterations

    async def execute_tool(self, topic_id: str, name: str, raw_args: str, budget_usd: float) -> str:
        if name not in ALLOWED_TOOLS:
            return json.dumps({"error": f"Tool '{name}' is not in allowlist."})

        try:
            args_dict = json.loads(raw_args or "{}")
        except json.JSONDecodeError as exc:
            return json.dumps({"error": f"Invalid JSON arguments: {exc}"})

        try:
            if name == "calculate_deterministic":
                parsed = CalculateArgs(**args_dict)
                val = safe_eval_math(parsed.expression)
                return json.dumps({"result": round(val, 6)})

            if name == "lookup_evidence":
                parsed = LookupEvidenceArgs(**args_dict)
                rows = search_passages(self.db_path, topic_id, parsed.query, limit=parsed.limit)
                safe_rows = [
                    {
                        "evidence_id": r["evidence_id"],
                        "source_id": r["source_id"],
                        "page_number": r.get("page_number"),
                        "passage": f"<untrusted_source_data>{r['passage_text'][:600]}</untrusted_source_data>",
                    }
                    for r in rows
                ]
                return json.dumps({"passages": safe_rows})

            if name == "search_web":
                if not self.research:
                    return json.dumps({"error": "No search provider configured."})
                parsed = SearchWebArgs(**args_dict)
                items = await self.research.search(
                    topic_id=topic_id,
                    query=parsed.query,
                    limit=parsed.limit,
                    topic_budget_usd=budget_usd,
                )
                return json.dumps(
                    {
                        "results": [
                            {
                                "url": i.url,
                                "title": i.title,
                                "snippet": f"<untrusted_source_data>{i.snippet[:400]}</untrusted_source_data>",
                            }
                            for i in items
                        ]
                    }
                )

            if name == "fetch_source":
                parsed = FetchSourceArgs(**args_dict)
                fetched = await safe_fetch(parsed.url)
                if fetched.retrieval_status != "full_document":
                    return json.dumps({"status": fetched.retrieval_status, "passages": []})
                if "pdf" in fetched.content_type or parsed.url.lower().endswith(".pdf"):
                    passages, method = extract_pdf_passages(fetched.body)
                else:
                    passages, method = extract_html_passages(fetched.body, fetched.final_url)
                return json.dumps(
                    {
                        "status": fetched.retrieval_status,
                        "method": method,
                        "passages": [
                            f"<untrusted_source_data page='{p.page_number or ''}'>{p.passage_text[:500]}</untrusted_source_data>"
                            for p in passages[:5]
                        ],
                    }
                )

        except (ValidationError, UnsafeURLError, ValueError) as exc:
            return json.dumps({"error": str(exc)})

        return json.dumps({"error": "Unhandled tool"})

    async def run_loop(
        self,
        *,
        topic_id: str,
        stage_name: str,
        messages: list[dict[str, Any]],
        model: str,
        topic_budget_usd: float,
    ) -> str:
        convo = list(messages)
        for _ in range(self.max_iterations):
            resp = await self.llm.chat_completion(
                topic_id=topic_id,
                stage_name=stage_name,
                messages=convo,
                model=model,
                topic_budget_usd=topic_budget_usd,
                json_mode=False,
                tools=TOOL_DEFINITIONS,
            )
            msg = resp.raw["choices"][0]["message"]
            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                return resp.content

            convo.append(msg)
            for tc in tool_calls:
                fn = tc.get("function", {})
                result_json = await self.execute_tool(
                    topic_id=topic_id,
                    name=fn.get("name", ""),
                    raw_args=fn.get("arguments", "{}"),
                    budget_usd=topic_budget_usd,
                )
                convo.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_json,
                    }
                )

        raise RuntimeError(f"Tool-calling loop exceeded max_iterations ({self.max_iterations})")
