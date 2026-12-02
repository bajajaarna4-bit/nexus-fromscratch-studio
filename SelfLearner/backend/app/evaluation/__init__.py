"""Evaluation, Reflection, Curriculum Engine, and Benchmark Suite module."""
from app.evaluation.benchmarks import (
    WEEKLY_INTERVAL_SECONDS,
    BenchmarkRun,
    BenchmarkSuite,
    BenchmarkTask,
    BenchmarkTaskScore,
    BenchmarkTrendReport,
    default_benchmark_tasks,
)
from app.evaluation.curriculum import (
    CurriculumEngine,
    CurriculumMetrics,
    KnowledgeGap,
    PracticeTask,
)
from app.evaluation.evaluator import BaseEvaluator, EvaluationResult, EvaluationScore
from app.evaluation.reflection import (
    LessonRecord,
    LessonsVectorStore,
    ReflectionModule,
    TaskAttempt,
    TaskImprovementMetric,
    TaskImprovementTracker,
    TaskReflection,
)

__all__ = [
    "BaseEvaluator",
    "EvaluationResult",
    "EvaluationScore",
    "TaskReflection",
    "LessonRecord",
    "TaskAttempt",
    "TaskImprovementMetric",
    "TaskImprovementTracker",
    "LessonsVectorStore",
    "ReflectionModule",
    "CurriculumEngine",
    "CurriculumMetrics",
    "KnowledgeGap",
    "PracticeTask",
    "BenchmarkSuite",
    "BenchmarkTask",
    "BenchmarkTaskScore",
    "BenchmarkRun",
    "BenchmarkTrendReport",
    "WEEKLY_INTERVAL_SECONDS",
    "default_benchmark_tasks",
]
