"""Unit tests for SelfLearner Curriculum Engine, Weekly Benchmark Evaluation Suite, and Metrics API."""

import inspect
import sys
import unittest
from pathlib import Path
from typing import Any, Coroutine, List, TypeVar

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.api.routes.metrics import (
    analyze_and_schedule_curriculum,
    get_all_metrics,
    get_benchmark_metrics,
    get_curriculum_metrics,
    run_curriculum_practice,
    trigger_benchmark_run,
)
from app.evaluation.benchmarks import (
    BenchmarkRun,
    BenchmarkSuite,
    BenchmarkTask,
    BenchmarkTrendReport,
)
from app.evaluation.curriculum import (
    CurriculumEngine,
    CurriculumMetrics,
    KnowledgeGap,
    PracticeTask,
)
from app.memory.manager import MemoryManager

T = TypeVar("T")


def run_coroutine_sync(coro: Coroutine[Any, Any, T]) -> T:
    """Reliable coroutine trampoline runner executing async functions synchronously."""
    stack: List[Any] = [coro]
    val: Any = None
    exc: Any = None
    while stack:
        current = stack[-1]
        try:
            if exc is not None:
                to_raise = exc
                exc = None
                sub = current.throw(to_raise)
            else:
                sub = current.send(val)
            val = None
            if inspect.iscoroutine(sub):
                stack.append(sub)
            else:
                val = sub
        except StopIteration as e:
            stack.pop()
            val = e.value
            exc = None
        except Exception as e:
            stack.pop()
            exc = e
    if exc is not None:
        raise exc
    return val


class AsyncTestMixin:
    def run_async(self, coro: Coroutine[Any, Any, T]) -> T:
        return run_coroutine_sync(coro)


class TestCurriculumEngine(AsyncTestMixin, unittest.TestCase):
    """Test episodic/semantic knowledge gap detection, practice task generation, and idle scheduling."""

    def setUp(self) -> None:
        self.memory = MemoryManager(data_dir=":memory:", qdrant_url=None)
        self.executed_goals: List[str] = []

        async def mock_executor(goal: str) -> dict:
            self.executed_goals.append(goal)
            return {"success": True, "status": "completed", "final_answer": f"Practiced: {goal}"}

        self.engine = CurriculumEngine(
            memory=self.memory,
            agent_executor=mock_executor,
            failure_threshold=2,
            confidence_threshold=0.65,
        )

    def test_analyze_detects_repeated_failures_and_low_confidence(self) -> None:
        # Log 3 SQL failures in episodic memory
        for i in range(3):
            self.run_async(
                self.memory.store(
                    tier="episodic",
                    goal=f"Write SQL query #{i} joining users and orders",
                    steps_taken=["run sql"],
                    outcome="fail",
                    duration=1.2,
                    error_messages="OperationalError: no such column: user_id",
                    metadata={"task_type": "sql_queries"},
                )
            )

        # Log a passing task type (should NOT be flagged)
        self.run_async(
            self.memory.store(
                tier="episodic",
                goal="Read configuration file",
                steps_taken=["read_file"],
                outcome="success",
                duration=0.2,
                metadata={"task_type": "file_operations"},
            )
        )

        # Add a low-confidence semantic memory item on docker_networking
        self.run_async(
            self.memory.semantic.add(
                content="Docker bridge network DNS resolution details",
                source="web_search",
                confidence_score=0.40,
                metadata={"topic": "docker_networking"},
            )
        )

        gaps: List[KnowledgeGap] = self.engine.analyze_knowledge_gaps()
        gap_topics = {g.topic: g for g in gaps}

        self.assertIn("sql_queries", gap_topics)
        self.assertEqual(gap_topics["sql_queries"].gap_type, "repeated_failure")
        self.assertEqual(gap_topics["sql_queries"].failure_count, 3)

        self.assertIn("docker_networking", gap_topics)
        self.assertEqual(gap_topics["docker_networking"].gap_type, "low_confidence")
        self.assertLess(gap_topics["docker_networking"].avg_confidence, 0.65)

        self.assertNotIn("file_operations", gap_topics)

    def test_generate_and_run_practice_tasks_respects_idle_state(self) -> None:
        # Seed repeated failures
        for _ in range(2):
            self.run_async(
                self.memory.store(
                    tier="episodic",
                    goal="Parse malformed JSON API response",
                    steps_taken=["parse json"],
                    outcome="fail",
                    duration=0.5,
                    error_messages="JSONDecodeError: Expecting value",
                    metadata={"task_type": "data_parsing"},
                )
            )

        tasks: List[PracticeTask] = self.run_async(self.engine.generate_practice_tasks(max_tasks=2))
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].topic, "data_parsing")
        self.assertEqual(tasks[0].status, "scheduled")

        # When system is busy, idle practice must NOT execute
        self.engine.set_busy(True)
        ran_while_busy = self.run_async(self.engine.run_idle_practice(max_tasks=1))
        self.assertEqual(len(ran_while_busy), 0)
        self.assertEqual(len(self.executed_goals), 0)

        # When system becomes idle, practice executes and updates metrics
        self.engine.set_busy(False)
        ran_idle = self.run_async(self.engine.run_idle_practice(max_tasks=1))
        self.assertEqual(len(ran_idle), 1)
        self.assertEqual(ran_idle[0].status, "completed")
        self.assertEqual(ran_idle[0].outcome, "success")
        self.assertEqual(len(self.executed_goals), 1)

        metrics: CurriculumMetrics = self.engine.get_metrics()
        self.assertEqual(metrics.gaps_detected, 1)
        self.assertEqual(metrics.tasks_completed, 1)
        self.assertEqual(metrics.tasks_passed, 1)
        self.assertEqual(metrics.practice_pass_rate, 1.0)


class TestBenchmarkSuite(AsyncTestMixin, unittest.TestCase):
    """Test weekly benchmark execution, SQLite persistence, and improvement trend reporting."""

    def test_weekly_runs_measure_improvement_over_time(self) -> None:
        # Custom 2-task suite
        tasks = [
            BenchmarkTask(
                benchmark_id="b1",
                name="Fibonacci",
                category="code_generation",
                goal="Compute 10th Fibonacci number",
                expected_keywords=["55", "fibonacci"],
            ),
            BenchmarkTask(
                benchmark_id="b2",
                name="Vector Search",
                category="information_retrieval",
                goal="Explain cosine similarity",
                expected_keywords=["cosine", "similarity"],
            ),
        ]

        # Week 1 executor: weak answers (only 1 passes partially)
        async def week1_executor(goal: str) -> dict:
            if "Fibonacci" in goal:
                return {"status": "error", "final_answer": "", "iterations": 3, "error": "SyntaxError"}
            return {"status": "completed", "final_answer": "Cosine similarity measures vector angle.", "iterations": 2}

        # Week 2 executor: strong answers (both pass cleanly)
        async def week2_executor(goal: str) -> dict:
            if "Fibonacci" in goal:
                return {"status": "completed", "final_answer": "The 10th Fibonacci number is 55.", "iterations": 1}
            return {"status": "completed", "final_answer": "Cosine similarity compares normalized vectors.", "iterations": 1}

        suite = BenchmarkSuite(db_path=":memory:", tasks=tasks)

        run1: BenchmarkRun = self.run_async(
            suite.run_benchmarks(
                agent_executor=week1_executor,
                week_label="2026-W48",
                timestamp="2026-11-23T00:00:00+00:00",
            )
        )
        run2: BenchmarkRun = self.run_async(
            suite.run_benchmarks(
                agent_executor=week2_executor,
                week_label="2026-W49",
                timestamp="2026-11-30T00:00:00+00:00",
            )
        )

        self.assertLess(run1.overall_score, run2.overall_score)
        self.assertEqual(run2.overall_score, 1.0)
        self.assertEqual(run2.pass_rate, 1.0)

        trend: BenchmarkTrendReport = suite.get_trend_report()
        self.assertEqual(trend.total_runs, 2)
        self.assertTrue(trend.has_improved)
        self.assertGreater(trend.score_delta, 0.0)
        self.assertGreater(trend.pass_rate_delta, 0.0)
        self.assertEqual(len(trend.history), 2)
        self.assertEqual(trend.history[0]["week_label"], "2026-W48")
        self.assertEqual(trend.history[1]["week_label"], "2026-W49")


class TestMetricsAPIRoutes(AsyncTestMixin, unittest.TestCase):
    """Test FastAPI handler functions for /metrics, /metrics/curriculum, and /metrics/benchmarks."""

    def test_metrics_endpoints_end_to_end(self) -> None:
        # 1. Trigger benchmark run via API handler
        bench_run = self.run_async(trigger_benchmark_run(week_label="2026-W49"))
        self.assertGreater(bench_run.total_tasks, 0)
        self.assertGreater(bench_run.overall_score, 0.0)

        # 2. Fetch benchmark trend report
        trend = self.run_async(get_benchmark_metrics())
        self.assertGreaterEqual(trend.total_runs, 1)

        # 3. Analyze curriculum & schedule practice
        analysis = self.run_async(analyze_and_schedule_curriculum(max_tasks=3))
        self.assertGreaterEqual(analysis.gaps_detected, 0)

        # 4. Run idle practice
        practice_res = self.run_async(run_curriculum_practice(max_tasks=1))
        self.assertGreaterEqual(practice_res.executed_count, 0)

        # 5. Fetch curriculum metrics
        curr_metrics = self.run_async(get_curriculum_metrics())
        self.assertIsNotNone(curr_metrics)

        # 6. Fetch unified metrics payload
        unified = self.run_async(get_all_metrics())
        self.assertIsNotNone(unified.curriculum)
        self.assertIsNotNone(unified.benchmarks)
        self.assertIsNotNone(unified.skills)
        self.assertIsInstance(unified.task_improvement, dict)


if __name__ == "__main__":
    unittest.main()
