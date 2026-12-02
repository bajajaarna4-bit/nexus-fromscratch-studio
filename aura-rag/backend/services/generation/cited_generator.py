import json
import re

from domain.interfaces.llm_provider import ILLMProvider
from domain.interfaces.reranker_provider import RerankedItem
from domain.schemas.generation_schema import GroundedGenerationResult
from services.generation.prompt_templates import (
    GROUNDED_SYSTEM_PROMPT,
    REPAIR_SYSTEM_PROMPT,
    build_grounded_user_prompt,
)


class CitedGenerator:
    """Structured citation-grounded generator with automatic JSON repair retry loop."""

    def __init__(self, llm: ILLMProvider, max_retries: int = 2) -> None:
        self.llm = llm
        self.max_retries = max_retries

    async def generate_cited(
        self,
        query: str,
        context_items: list[RerankedItem],
    ) -> GroundedGenerationResult:
        numbered = [(idx, item.content) for idx, item in enumerate(context_items, start=1)]
        user_prompt = build_grounded_user_prompt(query, numbered)

        last_error = ""
        raw_output = ""
        for attempt in range(self.max_retries + 1):
            sys_prompt = GROUNDED_SYSTEM_PROMPT if attempt == 0 else f"{GROUNDED_SYSTEM_PROMPT}\n\n{REPAIR_SYSTEM_PROMPT}\nError: {last_error}"
            resp = await self.llm.generate(
                system_prompt=sys_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
            )
            raw_output = resp.content.strip()
            try:
                parsed_json = self._extract_json(raw_output)
                return GroundedGenerationResult.model_validate(parsed_json)
            except Exception as exc:
                last_error = str(exc)

        # Graceful fallback if LLM failed schema validation on all retries
        return GroundedGenerationResult(
            answer=raw_output or "Unable to generate a structured citation-grounded response.",
            claims=[],
            llm_confidence=0.25,
            unsupported_claims=["Schema validation failed after retries"],
        )

    @staticmethod
    def _extract_json(raw: str) -> dict:
        cleaned = raw.strip()
        fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
        if fence:
            cleaned = fence.group(1)
        data = json.loads(cleaned)
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object at root")
        return data
