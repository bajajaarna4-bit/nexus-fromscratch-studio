"""Curriculum Engine: analyzes episodic and semantic memory to detect knowledge gaps,
generates targeted practice tasks, and schedules them for execution during idle time.
"""

import asyncio
import logging
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.agent.providers import BaseLLMProvider
from app.memory.episodic import EpisodicTask
from app.memory.manager import MemoryManager

logger = logging.getLogger("selflearner.evaluation.curriculum")


class KnowledgeGap(BaseModel):
    """Represents a detected weakness or low-confidence area in the agent's history."""
    gap_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    topic: str
    gap_type: Literal["repeated_failure", "low_confidence", "combined"]
    failure_count: int = 0
    total_attempts: int = 0
    failure_rate: float = 0.0
    avg_confidence: float = 1.0
    sample_errors: List[str] = Field(default_factory=list)
    sample_goals: List[str] = Field(default_factory=list)
    priority_score: float = Field(ge=0.0, le=1.0, default=0.5)
    detected_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PracticeTask(BaseModel):
    """A self-generated practice task targeting a specific knowledge gap."""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    gap_id: str
    topic: str
    goal: str
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    expected_criteria: List[str] = Field(default_factory=list)
    status: Literal["scheduled", "running", "completed", "failed"] = "scheduled"
    scheduled_for: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    executed_at: Optional[str] = None
    outcome: Optional[Literal["success", "fail"]] = None
    score: Optional[float] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None


class CurriculumMetrics(BaseModel):
    """Aggregated metrics for the Curriculum Engine."""
    gaps_detected: int = 0
    tasks_scheduled: int = 0
    tasks_completed: int = 0
    tasks_passed: int = 0
    practice_pass_rate: float = 0.0
    is_idle_scheduler_running: bool = False
    is_system_busy: bool = False
    last_analysis_at: Optional[str] = None
    last_practice_run_at: Optional[str] = None
    top_gaps: List[KnowledgeGap] = Field(default_factory=list)


AgentTaskExecutor = Callable[[str], Awaitable[Any]]


class CurriculumEngine:
    """Autonomous Curriculum Engine:
    1. Analyzes episodic memory for repeated failures and semantic memory for low-confidence topics.
    2. Generates targeted practice tasks to remediate identified knowledge gaps.
    3. Schedules and runs practice tasks during system idle windows.
    """

    def __init__(
        self,
        memory: Optional[MemoryManager] = None,
        agent_executor: Optional[AgentTaskExecutor] = None,
        provider: Optional[BaseLLMProvider] = None,
        failure_threshold: int = 2,
        failure_rate_threshold: float = 0.4,
        confidence_threshold: float = 0.65,
        idle_interval_seconds: float = 60.0,
    ) -> None:
        self.memory = memory or MemoryManager()
        self.agent_executor = agent_executor
        self.provider = provider
        self.failure_threshold = failure_threshold
        self.failure_rate_threshold = failure_rate_threshold
        self.confidence_threshold = confidence_threshold
        self.idle_interval_seconds = idle_interval_seconds

        self._gaps: Dict[str, KnowledgeGap] = {}
        self._practice_queue: List[PracticeTask] = []
        self._completed_tasks: List[PracticeTask] = []

        self._is_busy: bool = False
        self._scheduler_task: Optional[asyncio.Task[Any]] = None
        self._scheduler_running: bool = False
        self._last_analysis_at: Optional[str] = None
        self._last_practice_run_at: Optional[str] = None

    def set_busy(self, busy: bool) -> None:
        """Mark whether the agent is currently serving an active user request."""
        self._is_busy = busy

    def is_idle(self) -> bool:
        """Return True when no foreground user task is active."""
        return not self._is_busy

    # -------------------------------------------------------------------------
    # Step 1: Episodic & Semantic Knowledge Gap Analysis
    # -------------------------------------------------------------------------

    def analyze_knowledge_gaps(self, lookback_limit: int = 200) -> List[KnowledgeGap]:
        """Inspect episodic task history and semantic records to identify knowledge gaps."""
        tasks: List[EpisodicTask] = self.memory.episodic.list_tasks(limit=lookback_limit)

        # Group episodic tasks by topic/task_type
        topic_stats: Dict[str, Dict[str, Any]] = {}
        for t in tasks:
            topic = self._extract_topic(t)
            if topic not in topic_stats:
                topic_stats[topic] = {
                    "total": 0,
                    "failures": 0,
                    "errors": [],
                    "goals": [],
                }
            stats = topic_stats[topic]
            stats["total"] += 1
            if t.outcome == "fail":
                stats["failures"] += 1
                if t.error_messages and t.error_messages not in stats["errors"]:
                    stats["errors"].append(t.error_messages[:200])
            if t.goal and t.goal not in stats["goals"]:
                stats["goals"].append(t.goal[:150])

        # Group semantic memory records with low confidence
        low_conf_topics: Dict[str, List[float]] = {}
        for rec in self.memory.semantic._local_records.values():
            if rec.confidence_score < self.confidence_threshold:
                topic = self._extract_topic_from_text(
                    rec.metadata.get("topic") or rec.metadata.get("task_type") or rec.content
                )
                low_conf_topics.setdefault(topic, []).append(rec.confidence_score)

        detected_gaps: List[KnowledgeGap] = []
        all_topics = set(topic_stats.keys()) | set(low_conf_topics.keys())

        for topic in all_topics:
            ep = topic_stats.get(topic, {"total": 0, "failures": 0, "errors": [], "goals": []})
            total = ep["total"]
            failures = ep["failures"]
            failure_rate = round(failures / total, 4) if total > 0 else 0.0

            has_repeated_failures = (
                failures >= self.failure_threshold
                or (total >= 2 and failure_rate >= self.failure_rate_threshold)
            )

            conf_scores = low_conf_topics.get(topic, [])
            has_low_confidence = len(conf_scores) > 0
            avg_conf = round(sum(conf_scores) / len(conf_scores), 4) if conf_scores else 1.0

            if not has_repeated_failures and not has_low_confidence:
                continue

            if has_repeated_failures and has_low_confidence:
                gap_type: Literal["repeated_failure", "low_confidence", "combined"] = "combined"
            elif has_repeated_failures:
                gap_type = "repeated_failure"
            else:
                gap_type = "low_confidence"

            # Priority combines failure rate, failure volume, and confidence deficit
            priority = min(
                1.0,
                round(
                    (failure_rate * 0.5)
                    + (min(failures, 5) / 5.0 * 0.25)
                    + ((1.0 - avg_conf) * 0.25 if has_low_confidence else 0.0),
                    4,
                ),
            )
            if gap_type == "low_confidence" and priority < 0.2:
                priority = round(max(0.25, 1.0 - avg_conf), 4)

            gap = KnowledgeGap(
                topic=topic,
                gap_type=gap_type,
                failure_count=failures,
                total_attempts=total,
                failure_rate=failure_rate,
                avg_confidence=avg_conf,
                sample_errors=ep["errors"][:3],
                sample_goals=ep["goals"][:3],
                priority_score=priority,
            )
            detected_gaps.append(gap)
            self._gaps[topic] = gap

        detected_gaps.sort(key=lambda g: g.priority_score, reverse=True)
        self._last_analysis_at = datetime.now(timezone.utc).isoformat()
        logger.info(f"Curriculum analysis complete: detected {len(detected_gaps)} knowledge gaps.")
        return detected_gaps

    def _extract_topic(self, task: EpisodicTask) -> str:
        """Resolve a normalized topic key from an episodic task."""
        if task.metadata and task.metadata.get("task_type"):
            return str(task.metadata["task_type"]).lower().strip()
        return self._extract_topic_from_text(task.goal)

    def _extract_topic_from_text(self, text: str) -> str:
        """Infer a concise topic label from natural language goal/content."""
        lower = text.lower()
        keyword_map = [
            ("sql_queries", ("sql", "sqlite", "postgres", "query", "database", "select ")),
            ("python_coding", ("python", "script", "function", "algorithm", "code", "refactor")),
            ("data_parsing", ("json", "csv", "xml", "parse", "extract", "regex")),
            ("api_integration", ("api", "http", "endpoint", "rest", "fastapi", "webhook")),
            ("file_operations", ("file", "read_file", "write_file", "directory", "path")),
            ("web_research", ("search", "web", "documentation", "article", "summarize")),
        ]
        for topic_name, keywords in keyword_map:
            if any(kw in lower for kw in keywords):
                return topic_name

        words = [
            w for w in re.findall(r"[a-zA-Z]{4,}", lower)
            if w not in ("task", "goal", "step", "error", "failed", "with", "from", "that", "this")
        ]
        return "_".join(words[:2]) if words else "general_reasoning"

    # -------------------------------------------------------------------------
    # Step 2: Practice Task Generation & Idle Scheduling
    # -------------------------------------------------------------------------

    async def generate_practice_tasks(
        self,
        gaps: Optional[List[KnowledgeGap]] = None,
        max_tasks: int = 5,
    ) -> List[PracticeTask]:
        """Generate targeted practice tasks for detected gaps and schedule them."""
        target_gaps = gaps if gaps is not None else self.analyze_knowledge_gaps()
        if not target_gaps:
            return []

        existing_goals = {t.goal for t in self._practice_queue if t.status == "scheduled"}
        created: List[PracticeTask] = []

        for gap in target_gaps[:max_tasks]:
            difficulty: Literal["beginner", "intermediate", "advanced"] = (
                "beginner" if gap.failure_rate >= 0.7 or gap.avg_confidence < 0.4 else "intermediate"
            )
            goal = await self._build_practice_goal(gap, difficulty)
            if goal in existing_goals:
                continue

            criteria = [
                f"Successfully resolve {gap.topic} without recurring errors",
                "Verify output accuracy before finalizing",
            ]
            if gap.sample_errors:
                criteria.append(f"Avoid previous failure pattern: {gap.sample_errors[0][:80]}")

            task = PracticeTask(
                gap_id=gap.gap_id,
                topic=gap.topic,
                goal=goal,
                difficulty=difficulty,
                expected_criteria=criteria,
                status="scheduled",
            )
            self._practice_queue.append(task)
            existing_goals.add(goal)
            created.append(task)

        logger.info(f"Scheduled {len(created)} practice tasks into idle curriculum queue.")
        return created

    async def _build_practice_goal(self, gap: KnowledgeGap, difficulty: str) -> str:
        """Build a concrete practice prompt for a gap using LLM if available or deterministic templates."""
        if self.provider is not None:
            try:
                err_ctx = "; ".join(gap.sample_errors[:2]) or "none recorded"
                prompt = (
                    f"Generate ONE concise, self-contained {difficulty} practice task goal for an AI agent "
                    f"struggling with topic '{gap.topic}' (gap_type={gap.gap_type}, errors={err_ctx}). "
                    f"Return only the practice task goal sentence."
                )
                res = await self.provider.generate([{"role": "user", "content": prompt}])
                if res.content and len(res.content.strip()) > 15:
                    return res.content.strip()
            except Exception as exc:
                logger.debug(f"LLM practice goal generation fallback: {exc}")

        error_hint = f" Focus on avoiding: {gap.sample_errors[0][:80]}." if gap.sample_errors else ""
        return (
            f"[Practice - {difficulty.title()}] Solve a focused {gap.topic.replace('_', ' ')} exercise: "
            f"validate inputs, handle edge cases cleanly, and verify the final result.{error_hint}"
        )

    async def run_idle_practice(self, max_tasks: int = 1) -> List[PracticeTask]:
        """Execute scheduled practice tasks if the system is idle."""
        if not self.is_idle():
            logger.debug("Skipping idle practice run: system is currently busy.")
            return []

        scheduled = [t for t in self._practice_queue if t.status == "scheduled"]
        if not scheduled:
            return []

        executed: List[PracticeTask] = []
        for task in scheduled[:max_tasks]:
            task.status = "running"
            start = time.perf_counter()
            success = False
            error_msg = None

            try:
                if self.agent_executor is not None:
                    result = await self.agent_executor(task.goal)
                    status_val = getattr(result, "status", None)
                    if status_val is not None:
                        success = (status_val == "completed")
                        error_msg = getattr(result, "error", None)
                    elif isinstance(result, dict):
                        success = bool(result.get("success", True))
                        error_msg = result.get("error")
                    else:
                        success = True
                else:
                    # Standalone simulation when no external executor is attached
                    success = True
            except Exception as exc:
                success = False
                error_msg = str(exc)

            duration = round(time.perf_counter() - start, 3)
            task.duration_seconds = duration
            task.executed_at = datetime.now(timezone.utc).isoformat()
            task.outcome = "success" if success else "fail"
            task.status = "completed" if success else "failed"
            task.score = 1.0 if success else 0.0
            task.error_message = error_msg

            # Record practice outcome in episodic memory
            await self.memory.store(
                tier="episodic",
                goal=task.goal,
                steps_taken=[f"Curriculum practice on {task.topic} ({task.difficulty})"],
                outcome=task.outcome,
                duration=duration,
                error_messages=error_msg or "",
                metadata={
                    "task_type": task.topic,
                    "is_curriculum_practice": True,
                    "gap_id": task.gap_id,
                    "practice_task_id": task.task_id,
                },
            )

            self._completed_tasks.append(task)
            executed.append(task)

        self._last_practice_run_at = datetime.now(timezone.utc).isoformat()
        logger.info(f"Idle practice run finished: executed {len(executed)} task(s).")
        return executed

    # -------------------------------------------------------------------------
    # Background Idle Scheduler
    # -------------------------------------------------------------------------

    def start_idle_scheduler(self) -> None:
        """Start background asyncio loop that triggers curriculum practice during idle windows."""
        if self._scheduler_running:
            return
        self._scheduler_running = True
        self._scheduler_task = asyncio.create_task(self._idle_loop())
        logger.info(f"Curriculum idle scheduler started (interval={self.idle_interval_seconds}s).")

    async def stop_idle_scheduler(self) -> None:
        """Gracefully stop the background idle scheduler."""
        self._scheduler_running = False
        if self._scheduler_task and not self._scheduler_task.done():
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        self._scheduler_task = None
        logger.info("Curriculum idle scheduler stopped.")

    async def _idle_loop(self) -> None:
        while self._scheduler_running:
            try:
                if self.is_idle():
                    if not [t for t in self._practice_queue if t.status == "scheduled"]:
                        await self.generate_practice_tasks(max_tasks=3)
                    await self.run_idle_practice(max_tasks=1)
                await asyncio.sleep(self.idle_interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error(f"Error in curriculum idle scheduler: {exc}")
                await asyncio.sleep(self.idle_interval_seconds)

    # -------------------------------------------------------------------------
    # Accessors & Metrics
    # -------------------------------------------------------------------------

    def list_gaps(self) -> List[KnowledgeGap]:
        return sorted(self._gaps.values(), key=lambda g: g.priority_score, reverse=True)

    def list_practice_tasks(self, status: Optional[str] = None) -> List[PracticeTask]:
        if status:
            return [t for t in self._practice_queue if t.status == status]
        return list(self._practice_queue)

    def get_metrics(self) -> CurriculumMetrics:
        scheduled = [t for t in self._practice_queue if t.status == "scheduled"]
        completed = [t for t in self._practice_queue if t.status in ("completed", "failed")]
        passed = [t for t in completed if t.outcome == "success"]
        pass_rate = round(len(passed) / len(completed), 4) if completed else 0.0

        return CurriculumMetrics(
            gaps_detected=len(self._gaps),
            tasks_scheduled=len(scheduled),
            tasks_completed=len(completed),
            tasks_passed=len(passed),
            practice_pass_rate=pass_rate,
            is_idle_scheduler_running=self._scheduler_running,
            is_system_busy=self._is_busy,
            last_analysis_at=self._last_analysis_at,
            last_practice_run_at=self._last_practice_run_at,
            top_gaps=self.list_gaps()[:10],
        )
