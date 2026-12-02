from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
import httpx

from backend.app.core.config import settings
from backend.app.llm.interface import (
    LLMAdjudicationResult,
    LLMPlanResult,
    LLMProvider,
    LLMUsage,
)
from backend.app.llm.mock import MockLLMProvider


class OpenAILLMProvider(LLMProvider):
    """OpenAI ChatCompletions provider with fallback to MockLLM if offline/unconfigured."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model = model
        self._fallback = MockLLMProvider()

    async def _chat_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            res.raise_for_status()
            data = res.json()
            content = data["choices"][0]["message"]["content"]
            return {"parsed": json.loads(content), "usage": data.get("usage", {})}

    async def plan_dag(
        self,
        goal: str,
        available_capabilities: List[str],
        context: Dict[str, Any] | None = None,
    ) -> LLMPlanResult:
        try:
            res = await self._chat_json(
                "You are NEXUS DAG Planner. Output JSON with keys: nodes, edges, rationale. Only use provided capabilities.",
                f"Goal: {goal}\nCapabilities: {available_capabilities}",
            )
            parsed = res["parsed"]
            return LLMPlanResult(
                dag=parsed["dag"],
                rationale=parsed.get("rationale", "OpenAI planned DAG"),
                usage=LLMUsage(
                    prompt_tokens=res["usage"].get("prompt_tokens", 0),
                    completion_tokens=res["usage"].get("completion_tokens", 0),
                    model=self.model,
                ),
            )
        except Exception:
            return await self._fallback.plan_dag(goal, available_capabilities, context)

    async def replan_subdag(
        self,
        goal: str,
        failed_node_id: str,
        error_reason: str,
        remaining_nodes: List[Dict[str, Any]],
        available_capabilities: List[str],
    ) -> LLMPlanResult:
        return await self._fallback.replan_subdag(
            goal, failed_node_id, error_reason, remaining_nodes, available_capabilities
        )

    async def adjudicate_conflict(
        self,
        question: str,
        candidate_a: Dict[str, Any],
        candidate_b: Dict[str, Any],
    ) -> LLMAdjudicationResult:
        return await self._fallback.adjudicate_conflict(question, candidate_a, candidate_b)


def get_llm_provider(provider_name: Optional[str] = None) -> LLMProvider:
    name = (provider_name or settings.LLM_PROVIDER).lower()
    if name == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMProvider(api_key=settings.OPENAI_API_KEY)
    return MockLLMProvider()
