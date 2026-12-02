import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.memory.episodic import EpisodicMemory, EpisodicTask
from app.memory.semantic import SemanticMemory, SemanticRecord, SearchResult, cosine_similarity
from app.memory.short_term import ContextItem, ShortTermMemory

logger = get_logger("selflearner.memory.manager")

TierName = Literal["short_term", "semantic", "episodic"]


class StoreResult(BaseModel):
    """Result of a memory store operation."""
    id: str
    tier: str
    success: bool = True
    message: str = "Stored successfully"
    record: Optional[Any] = None


class RetrievalBundle(BaseModel):
    """Unified retrieval payload spanning across all three memory tiers."""
    query: str
    semantic_results: List[SearchResult] = Field(default_factory=list)
    episodic_results: List[EpisodicTask] = Field(default_factory=list)
    short_term_context: List[Dict[str, Any]] = Field(default_factory=list)


class ConsolidationReport(BaseModel):
    """Report detailing actions performed during memory consolidation."""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duplicates_merged: int = 0
    episodic_consolidated: int = 0
    short_term_summarized: bool = False
    details: List[str] = Field(default_factory=list)


class MemoryManager:
    """Orchestrates the three-tier memory architecture:
    
    1. Short-term: in-memory conversation/task context with token limits and automatic summarization.
    2. Long-term semantic memory: vector database (Qdrant) with embeddings, source, and similarity search.
    3. Episodic memory: SQLite table logging tasks (goals, steps taken, outcomes, errors, duration).
    """

    def __init__(
        self,
        short_term: Optional[ShortTermMemory] = None,
        semantic: Optional[SemanticMemory] = None,
        episodic: Optional[EpisodicMemory] = None,
        data_dir: Union[str, Path] = "data/memory",
        qdrant_url: Optional[str] = "http://localhost:6333",
        max_short_term_tokens: int = 2000,
    ) -> None:
        is_in_memory = str(data_dir) == ":memory:"
        if not is_in_memory:
            self.data_dir = Path(data_dir)
            self.data_dir.mkdir(parents=True, exist_ok=True)
        else:
            self.data_dir = Path("./data/memory")

        self.short_term = short_term or ShortTermMemory(max_tokens=max_short_term_tokens)
        self.semantic = semantic or SemanticMemory(
            qdrant_url=qdrant_url,
            collection_name="selflearner_memory",
        )
        self.episodic = episodic or EpisodicMemory(
            db_path=":memory:" if is_in_memory else self.data_dir / "episodic.db"
        )

    async def store(
        self,
        content: Optional[str] = None,
        tier: TierName = "semantic",
        # Short-term specific parameters
        role: str = "user",
        # Semantic specific parameters
        source: str = "agent",
        confidence_score: float = 1.0,
        embedding: Optional[List[float]] = None,
        # Episodic specific parameters
        goal: Optional[str] = None,
        steps_taken: Optional[Union[List[Any], str]] = None,
        outcome: Optional[Literal["success", "fail"]] = None,
        duration: float = 0.0,
        error_messages: Optional[str] = None,
        # Shared
        metadata: Optional[Dict[str, Any]] = None,
        record_id: Optional[str] = None,
    ) -> StoreResult:
        """Store information into the appropriate memory tier."""
        meta = metadata or {}

        # 1. Short-Term Tier
        if tier == "short_term":
            if not content:
                raise ValueError("content is required when storing in short_term memory")
            item = self.short_term.add(
                role=role,
                content=content,
                metadata=meta,
                item_id=record_id,
            )
            return StoreResult(id=item.id, tier="short_term", record=item)

        # 2. Episodic Tier
        elif tier == "episodic":
            actual_goal = goal or content or "Unspecified Goal"
            actual_steps = steps_taken or []
            actual_outcome = outcome or "success"
            task = self.episodic.log_task(
                goal=actual_goal,
                steps_taken=actual_steps,
                outcome=actual_outcome,
                duration=duration,
                error_messages=error_messages,
                metadata=meta,
                task_id=record_id,
            )
            return StoreResult(id=task.task_id, tier="episodic", record=task)

        # 3. Semantic Tier (Default)
        else:
            if not content:
                raise ValueError("content is required when storing in semantic memory")
            record = await self.semantic.add(
                content=content,
                source=source,
                confidence_score=confidence_score,
                metadata=meta,
                record_id=record_id,
                embedding=embedding,
            )
            return StoreResult(id=record.id, tier="semantic", record=record)

    async def retrieve(
        self,
        query: str,
        k: int = 5,
        tiers: Optional[List[TierName]] = None,
        min_confidence: float = 0.0,
    ) -> RetrievalBundle:
        """Retrieve relevant context across memory tiers."""
        active_tiers = set(tiers or ["short_term", "semantic", "episodic"])
        bundle = RetrievalBundle(query=query)

        # Retrieve from Semantic memory
        if "semantic" in active_tiers:
            bundle.semantic_results = await self.semantic.search(
                query=query,
                limit=k,
                min_confidence=min_confidence,
            )

        # Retrieve from Episodic memory
        if "episodic" in active_tiers:
            bundle.episodic_results = self.episodic.search_tasks(
                query=query,
                limit=k,
            )

        # Retrieve from Short-term context
        if "short_term" in active_tiers:
            bundle.short_term_context = self.short_term.get_context()

        return bundle

    async def forget(self, record_id: str, tier: Optional[TierName] = None) -> bool:
        """Remove a memory record by ID from a specific tier or search across all tiers."""
        deleted = False

        if tier:
            if tier == "short_term":
                return self.short_term.forget(record_id)
            elif tier == "semantic":
                return await self.semantic.delete(record_id)
            elif tier == "episodic":
                return self.episodic.delete_task(record_id)
            return False

        # If tier not specified, attempt removal from all three tiers
        if self.short_term.forget(record_id):
            deleted = True
        if await self.semantic.delete(record_id):
            deleted = True
        if self.episodic.delete_task(record_id):
            deleted = True

        return deleted

    async def consolidate(
        self,
        similarity_threshold: float = 0.88,
        episodic_to_semantic: bool = True,
        max_episodic_to_process: int = 20,
    ) -> ConsolidationReport:
        """Consolidate memories:
        
        1. Semantic Deduplication: Merges near-duplicate records with cosine similarity >= threshold,
           preserving highest confidence scores and merged metadata.
        2. Episodic Reflection: Summarizes recent successful recipes and recurring failures into semantic memory.
        3. Short-Term Pruning: Compresses older dialogue context if approaching capacity.
        """
        report = ConsolidationReport()

        # Part 1: Deduplicate Semantic Memories
        records = await self.semantic.list_all()
        to_delete: set[str] = set()

        for i in range(len(records)):
            r1 = records[i]
            if r1.id in to_delete:
                continue

            for j in range(i + 1, len(records)):
                r2 = records[j]
                if r2.id in to_delete:
                    continue

                sim = cosine_similarity(r1.embedding, r2.embedding)
                if sim >= similarity_threshold:
                    # Preserve the higher-trust record as primary so low-trust content never overwrites high-trust memories
                    t1 = float(r1.metadata.get("trust_score", self.semantic.trust_policy.score_source(r1.source)))
                    t2 = float(r2.metadata.get("trust_score", self.semantic.trust_policy.score_source(r2.source)))
                    primary, secondary = (r1, r2) if t1 >= t2 else (r2, r1)

                    best_confidence = max(primary.confidence_score, secondary.confidence_score)
                    merged_meta = {**secondary.metadata, **primary.metadata, "consolidated_from": [primary.id, secondary.id]}
                    primary.confidence_score = best_confidence
                    primary.metadata = merged_meta

                    to_delete.add(secondary.id)
                    report.duplicates_merged += 1
                    report.details.append(
                        f"Merged duplicate semantic records '{secondary.id}' into '{primary.id}' (sim={round(sim, 3)})"
                    )
                    if primary is r2:
                        break

        for del_id in to_delete:
            await self.semantic.delete(del_id)

        # Part 2: Summarize Episodic Task Insights into Semantic Knowledge
        if episodic_to_semantic:
            recent_tasks = self.episodic.list_tasks(limit=max_episodic_to_process)
            for task in recent_tasks:
                if task.metadata.get("consolidated"):
                    continue

                if task.outcome == "success" and task.steps_taken:
                    summary_text = (
                        f"Successful Strategy for '{task.goal}': Executed {len(task.steps_taken)} steps "
                        f"in {task.duration}s. Steps: {task.steps_taken}"
                    )
                    await self.semantic.add(
                        content=summary_text,
                        source="episodic_consolidation",
                        confidence_score=0.95,
                        metadata={"origin_task_id": task.task_id, "type": "learned_strategy"},
                    )
                    task.metadata["consolidated"] = True
                    report.episodic_consolidated += 1
                    report.details.append(f"Consolidated successful task '{task.goal}' into semantic memory")

                elif task.outcome == "fail" and task.error_messages:
                    pitfall_text = (
                        f"Known Pitfall for '{task.goal}': Failed with error '{task.error_messages}'. "
                        f"Attempted steps: {task.steps_taken}"
                    )
                    await self.semantic.add(
                        content=pitfall_text,
                        source="episodic_consolidation",
                        confidence_score=0.90,
                        metadata={"origin_task_id": task.task_id, "type": "known_pitfall"},
                    )
                    task.metadata["consolidated"] = True
                    report.episodic_consolidated += 1
                    report.details.append(f"Consolidated failure pitfall '{task.goal}' into semantic memory")

        # Part 3: Short-term summarization if context is full
        if len(self.short_term.items) > 10 or self.short_term.current_tokens > (self.short_term.max_tokens * 0.75):
            self.short_term._summarize_and_prune()
            report.short_term_summarized = True
            report.details.append("Summarized aging short-term dialogue context")

        logger.info(
            f"Consolidation complete: {report.duplicates_merged} duplicates merged, "
            f"{report.episodic_consolidated} episodic tasks promoted."
        )
        return report

    async def clear_all(self) -> None:
        """Clear all memories across short-term, semantic, and episodic stores."""
        self.short_term.clear()
        await self.semantic.clear()
        self.episodic.clear()
