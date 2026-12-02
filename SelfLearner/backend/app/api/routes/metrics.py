"""Metrics & Evaluation REST API routes:
Exposes Curriculum Engine gaps/practice tasks, Weekly Benchmark Suite trends/runs,
Reflection task-improvement metrics, and Skill Library statistics.
"""

from typing import Annotated, Any, Dict, List, Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.evaluation.benchmarks import (
    BenchmarkRun,
    BenchmarkSuite,
    BenchmarkTrendReport,
)
from app.evaluation.curriculum import (
    CurriculumEngine,
    CurriculumMetrics,
    KnowledgeGap,
    PracticeTask,
)
from app.evaluation.reflection import ReflectionModule, TaskImprovementMetric
from app.memory.manager import MemoryManager
from app.skills.library import SkillLibrary

router = APIRouter(prefix="/metrics", tags=["Metrics & Evaluation"])

# Lazy-initialized shared instances for API access
_memory_manager: Optional[MemoryManager] = None
_curriculum_engine: Optional[CurriculumEngine] = None
_benchmark_suite: Optional[BenchmarkSuite] = None
_reflection_module: Optional[ReflectionModule] = None
_skill_library: Optional[SkillLibrary] = None


def get_memory_manager() -> MemoryManager:
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager


def get_curriculum_engine() -> CurriculumEngine:
    global _curriculum_engine
    if _curriculum_engine is None:
        _curriculum_engine = CurriculumEngine(memory=get_memory_manager())
    return _curriculum_engine


def get_benchmark_suite() -> BenchmarkSuite:
    global _benchmark_suite
    if _benchmark_suite is None:
        _benchmark_suite = BenchmarkSuite()
    return _benchmark_suite


def get_reflection_module() -> ReflectionModule:
    global _reflection_module
    if _reflection_module is None:
        _reflection_module = ReflectionModule(qdrant_url=None)
    return _reflection_module


def get_skill_library() -> SkillLibrary:
    global _skill_library
    if _skill_library is None:
        _skill_library = SkillLibrary()
    return _skill_library


class SkillSummaryMetrics(BaseModel):
    total_skills: int = 0
    total_invocations: int = 0
    overall_success_rate: float = 1.0
    total_rollbacks: int = 0
    skills: List[Dict[str, Any]] = Field(default_factory=list)


class UnifiedMetricsResponse(BaseModel):
    curriculum: CurriculumMetrics
    benchmarks: BenchmarkTrendReport
    task_improvement: Dict[str, TaskImprovementMetric]
    skills: SkillSummaryMetrics
    memory_episodic_count: int = 0


class CurriculumAnalysisResponse(BaseModel):
    gaps_detected: int
    tasks_scheduled: int
    gaps: List[KnowledgeGap]
    scheduled_tasks: List[PracticeTask]


class PracticeExecutionResponse(BaseModel):
    executed_count: int
    tasks: List[PracticeTask]


@router.get(
    "",
    response_model=UnifiedMetricsResponse,
    summary="Get All Self-Learning Metrics",
    description="Returns unified metrics across Curriculum Engine, Weekly Benchmarks, Reflection, and Skill Library.",
)
async def get_all_metrics() -> UnifiedMetricsResponse:
    curriculum = get_curriculum_engine()
    benchmarks = get_benchmark_suite()
    reflection = get_reflection_module()
    skills_lib = get_skill_library()
    memory = get_memory_manager()

    all_skills = skills_lib.list_skills()
    total_inv = sum(s.total_invocations for s in all_skills)
    total_succ = sum(sum(v.success_count for v in s.versions.values()) for s in all_skills)
    overall_sr = round(total_succ / total_inv, 4) if total_inv > 0 else 1.0
    total_rb = sum(len(s.rollback_history) for s in all_skills)

    skill_items = [
        {
            "name": s.name,
            "active_version": s.active_version,
            "total_invocations": s.total_invocations,
            "success_rate": s.current.success_rate,
            "rollbacks": len(s.rollback_history),
        }
        for s in all_skills
    ]

    return UnifiedMetricsResponse(
        curriculum=curriculum.get_metrics(),
        benchmarks=benchmarks.get_trend_report(),
        task_improvement=reflection.tracker.get_all_metrics(),
        skills=SkillSummaryMetrics(
            total_skills=len(all_skills),
            total_invocations=total_inv,
            overall_success_rate=overall_sr,
            total_rollbacks=total_rb,
            skills=skill_items,
        ),
        memory_episodic_count=memory.episodic.count(),
    )


@router.get(
    "/curriculum",
    response_model=CurriculumMetrics,
    summary="Get Curriculum Engine Metrics",
    description="Returns detected knowledge gaps, practice queue counts, and idle scheduler state.",
)
async def get_curriculum_metrics() -> CurriculumMetrics:
    return get_curriculum_engine().get_metrics()


@router.post(
    "/curriculum/analyze",
    response_model=CurriculumAnalysisResponse,
    summary="Analyze Knowledge Gaps & Schedule Practice",
    description="Scans episodic and semantic memory for knowledge gaps and schedules targeted practice tasks.",
)
async def analyze_and_schedule_curriculum(
    max_tasks: Annotated[int, Query(ge=1, le=20)] = 5,
) -> CurriculumAnalysisResponse:
    engine = get_curriculum_engine()
    gaps = engine.analyze_knowledge_gaps()
    scheduled = await engine.generate_practice_tasks(gaps=gaps, max_tasks=max_tasks)
    return CurriculumAnalysisResponse(
        gaps_detected=len(gaps),
        tasks_scheduled=len(scheduled),
        gaps=gaps,
        scheduled_tasks=scheduled,
    )


@router.post(
    "/curriculum/practice",
    response_model=PracticeExecutionResponse,
    summary="Run Idle Practice Tasks",
    description="Executes scheduled curriculum practice tasks when the system is idle.",
)
async def run_curriculum_practice(
    max_tasks: Annotated[int, Query(ge=1, le=10)] = 1,
) -> PracticeExecutionResponse:
    engine = get_curriculum_engine()
    executed = await engine.run_idle_practice(max_tasks=max_tasks)
    return PracticeExecutionResponse(
        executed_count=len(executed),
        tasks=executed,
    )


@router.get(
    "/benchmarks",
    response_model=BenchmarkTrendReport,
    summary="Get Benchmark Trend Report",
    description="Returns weekly benchmark score history, deltas, and longitudinal improvement status.",
)
async def get_benchmark_metrics(
    limit: Annotated[int, Query(ge=1, le=200)] = 52,
) -> BenchmarkTrendReport:
    return get_benchmark_suite().get_trend_report(limit=limit)


@router.post(
    "/benchmarks/run",
    response_model=BenchmarkRun,
    summary="Run Benchmark Suite",
    description="Executes all benchmark tasks immediately and stores the resulting scores in history.",
)
async def trigger_benchmark_run(
    week_label: Annotated[Optional[str], Query()] = None,
) -> BenchmarkRun:
    return await get_benchmark_suite().run_benchmarks(week_label=week_label)
