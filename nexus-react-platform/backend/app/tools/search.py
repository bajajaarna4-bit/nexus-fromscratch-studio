"""Knowledge retrieval and search tool."""

from __future__ import annotations
from typing import Any
from backend.app.tools.base import BaseTool, ToolPermissionScope


# Curated knowledge base for verified grounding
FACT_DATABASE: list[dict[str, Any]] = [
    {
        "id": "fact-001",
        "title": "Metropolis Alpha vs Cyberia Prime Demographics",
        "tags": ["demographics", "population", "cities", "growth"],
        "content": (
            "Between 2024 and 2026, Metropolis Alpha population grew from 4,200,000 to 4,380,000 (net gain of 180,000). "
            "Cyberia Prime grew from 2,900,000 to 3,170,000 (net gain of 270,000). "
            "Cyberia Prime exceeded Metropolis Alpha's net absolute growth by 90,000 citizens."
        ),
        "source": "Global Urban Census Bureau 2026",
    },
    {
        "id": "fact-002",
        "title": "Quantum Resistance Cryptography Benchmarks",
        "tags": ["cryptography", "quantum", "security", "kyber"],
        "content": (
            "ML-KEM (Kyber-768) demonstrates a handshake latency of 0.82ms on modern x86_64 cores. "
            "Memory footprint requires 2.4KB key size and 1.1KB ciphertext overhead."
        ),
        "source": "NIST Post-Quantum Cryptography Standard, Special Pub 800-208",
    },
    {
        "id": "fact-003",
        "title": "ReAct Framework Principles",
        "tags": ["react", "agents", "architecture", "loop"],
        "content": (
            "The ReAct (Reasoning + Acting) paradigm synergizes reasoning traces and task-specific actions. "
            "Reasoning traces allow the model to induce, track, and update action plans, handle exceptions, "
            "and synthesize grounded responses based on external tool observations."
        ),
        "source": "Yao et al., Princeton University & Google Research",
    },
    {
        "id": "fact-004",
        "title": "Global Renewable Energy Generation 2026",
        "tags": ["energy", "solar", "wind", "grid"],
        "content": (
            "In 2026, global solar photovoltaics reached 2.8 Terawatts installed capacity, "
            "producing 34% of net new grid capacity, while offshore wind expanded by 18% year-over-year."
        ),
        "source": "International Renewable Energy Agency (IRENA) 2026 Report",
    }
]


class KnowledgeSearchTool(BaseTool):
    """Retrieves grounded factual documents and citations."""

    name = "knowledge_search"
    description = (
        "Search verified knowledge repositories, research reports, and verified facts. "
        "Returns excerpts with source citations to prevent hallucinations."
    )
    scope = ToolPermissionScope.READ_ONLY
    is_sandboxed = True

    parameters_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Keywords or question to search for, e.g. 'Metropolis Alpha population growth'"
            },
            "top_k": {
                "type": "integer",
                "default": 3,
                "description": "Maximum number of citations to return"
            }
        },
        "required": ["query"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        query = str(arguments.get("query", "")).lower().strip()
        top_k = min(int(arguments.get("top_k", 3)), 10)

        if not query:
            return {"error": "Query cannot be empty."}

        terms = [t for t in query.split() if len(t) > 2]
        scored_facts: list[tuple[float, dict[str, Any]]] = []

        for fact in FACT_DATABASE:
            score = 0.0
            text = (fact["title"] + " " + fact["content"] + " " + " ".join(fact["tags"])).lower()
            for term in terms:
                if term in text:
                    score += 1.0
                if term in fact["title"].lower():
                    score += 2.0
            if score > 0:
                scored_facts.append((score, fact))

        scored_facts.sort(key=lambda x: x[0], reverse=True)
        results = [
            {
                "citation_id": item["id"],
                "title": item["title"],
                "source": item["source"],
                "content": item["content"],
                "relevance_score": round(score, 2),
            }
            for score, item in scored_facts[:top_k]
        ]

        return {
            "query": query,
            "total_found": len(results),
            "citations": results if results else [{"message": f"No direct matches found for query '{query}'. Try broader terms."}]
        }
