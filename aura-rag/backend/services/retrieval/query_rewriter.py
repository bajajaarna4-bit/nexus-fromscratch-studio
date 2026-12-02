import json

from domain.interfaces.llm_provider import ILLMProvider


class QueryRewriter:
    """Multi-query expansion and HyDE query transformer."""

    SYSTEM_PROMPT = (
        "ALTERNATIVE_QUERIES: Generate up to 3 concise search query variations as a JSON array of strings."
    )

    def __init__(self, llm: ILLMProvider) -> None:
        self.llm = llm

    async def expand_query(self, query: str) -> list[str]:
        try:
            resp = await self.llm.generate(
                system_prompt=self.SYSTEM_PROMPT,
                user_prompt=f"Original query: {query}",
                temperature=0.2,
                max_tokens=200,
            )
            parsed = json.loads(resp.content)
            if isinstance(parsed, list):
                cleaned = [str(q).strip() for q in parsed if str(q).strip()]
                if query not in cleaned:
                    cleaned.insert(0, query)
                return cleaned[:4]
        except Exception:
            pass
        return [query]
