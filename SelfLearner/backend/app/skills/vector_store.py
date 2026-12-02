"""Semantic vector storage and retrieval for agent skills by natural language description."""

import logging
from typing import Any, Dict, List, Optional

from app.memory.semantic import SemanticMemory, SemanticRecord
from app.skills.models import Skill

logger = logging.getLogger("selflearner.skills.vector")


class SkillVectorStore:
    """Dedicated vector collection ('skills') storing embeddings of skill descriptions for semantic lookup."""

    def __init__(
        self,
        qdrant_url: Optional[str] = "http://localhost:6333",
        vector_dim: int = 128,
        semantic_memory: Optional[SemanticMemory] = None,
    ) -> None:
        self.semantic_memory = semantic_memory or SemanticMemory(
            qdrant_url=qdrant_url,
            collection_name="skills",
            vector_dim=vector_dim,
        )

    async def index_skill(self, skill: Skill) -> str:
        """Embed and index a skill into the vector database using its name, description, tags, and schemas."""
        active_ver = skill.current
        input_props = list(active_ver.input_schema.get("properties", {}).keys())
        output_props = list(active_ver.output_schema.get("properties", {}).keys())
        tags_str = ", ".join(skill.tags) if skill.tags else "general"

        searchable_content = (
            f"Skill Name: {skill.name}\n"
            f"Description: {skill.description}\n"
            f"Tags: {tags_str}\n"
            f"Inputs: {', '.join(input_props)}\n"
            f"Outputs: {', '.join(output_props)}"
        )

        metadata: Dict[str, Any] = {
            "skill_id": skill.id,
            "name": skill.name,
            "description": skill.description,
            "active_version": skill.active_version,
            "success_rate": active_ver.success_rate,
            "invocations_count": active_ver.invocations_count,
            "tags": skill.tags,
            "input_schema": active_ver.input_schema,
            "output_schema": active_ver.output_schema,
            "is_learned_skill": True,
        }

        record: SemanticRecord = await self.semantic_memory.add(
            content=searchable_content,
            source=f"skill:{skill.name}:v{skill.active_version}",
            confidence_score=max(0.1, active_ver.success_rate),
            metadata=metadata,
            record_id=skill.id,
        )

        logger.info(
            f"Indexed skill '{skill.name}' (v{skill.active_version}) into 'skills' collection (id={record.id})"
        )
        return record.id

    async def search_by_description(
        self,
        query: str,
        k: int = 3,
        min_similarity: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """Retrieve skills matching a natural language query or task description by vector similarity."""
        clean_query = query.strip()
        if not clean_query:
            return []

        records = await self.semantic_memory.search(
            query=clean_query,
            limit=k,
            score_threshold=min_similarity,
        )

        matches: List[Dict[str, Any]] = []
        for r in records:
            rec = r.record
            meta = rec.metadata or {}
            matches.append({
                "skill_id": meta.get("skill_id", rec.id),
                "name": meta.get("name", ""),
                "description": meta.get("description", ""),
                "active_version": meta.get("active_version", 1),
                "success_rate": meta.get("success_rate", 1.0),
                "similarity_score": round(r.score, 4),
                "tags": meta.get("tags", []),
                "input_schema": meta.get("input_schema", {}),
                "output_schema": meta.get("output_schema", {}),
            })

        logger.info(f"Retrieved {len(matches)} matching skills for query '{clean_query}'.")
        return matches

    async def remove_skill(self, skill_id: str) -> bool:
        """Remove a skill embedding from the vector collection."""
        return await self.semantic_memory.delete(skill_id)
