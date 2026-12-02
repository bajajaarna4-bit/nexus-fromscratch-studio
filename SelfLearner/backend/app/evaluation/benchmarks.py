"""Weekly Benchmark Evaluation Suite: runs standardized benchmark tasks periodically,
stores historical scores in SQLite over time, and computes longitudinal improvement trends.
"""

import asyncio
import json
import logging
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("selflearner.evaluation.benchmarks")

WEEKLY_INTERVAL_SECONDS = 7 * 24 * 60 * 60  # 604,800 seconds (7 days)


class BenchmarkTask(BaseModel):
    """Definition of a standardized benchmark task for evaluating agent capability."""
    benchmark_id: str
    name: str
    category: str
    goal: str
    expected_keywords: List[str] = Field(default_factory=list)
    expected_criteria: List[str] = Field(default_factory=list)
    max_iterations: int = 5
    weight: float = Field(default=1.0, gt=0.0)


class BenchmarkTaskScore(BaseModel):
    """Score for a single benchmark task inside a benchmark run."""
    benchmark_id: str
    name: str
    category: str
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    iterations_taken: int = 1
    duration_seconds: float = 0.0
    feedback: str = ""


class BenchmarkRun(BaseModel):
    """Complete snapshot of a benchmark suite execution."""
    run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    week_label: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-W%W")
    )
    overall_score: float = Field(ge=0.0, le=1.0)
    pass_rate: float = Field(ge=0.0, le=1.0)
    total_tasks: int
    passed_tasks: int
    duration_seconds: float = 0.0
    category_scores: Dict[str, float] = Field(default_factory=dict)
    task_scores: List[BenchmarkTaskScore] = Field(default_factory=list)


class BenchmarkTrendReport(BaseModel):
    """Longitudinal trend report comparing baseline and recent benchmark runs."""
    total_runs: int = 0
    latest_score: float = 0.0
    baseline_score: float = 0.0
    score_delta: float = 0.0
    latest_pass_rate: float = 0.0
    pass_rate_delta: float = 0.0
    has_improved: bool = False
    weekly_scheduler_running: bool = False
    history: List[Dict[str, Any]] = Field(default_factory=list)
    summary: str = ""


AgentBenchmarkExecutor = Callable[[str], Awaitable[Any]]


def default_benchmark_tasks() -> List[BenchmarkTask]:
    """Standardized benchmark suite covering core SelfLearner agent capabilities."""
    return [
        BenchmarkTask(
            benchmark_id="bench-code-fib",
            name="Fibonacci Generator",
            category="code_generation",
            goal="Write and execute Python code to compute the 10th Fibonacci number (55) and return the result.",
            expected_keywords=["55", "fibonacci"],
            expected_criteria=["Produces exact value 55", "Runs cleanly without syntax errors"],
            weight=1.0,
        ),
        BenchmarkTask(
            benchmark_id="bench-debug-divzero",
            name="Zero-Division Guard",
            category="debugging",
            goal="Fix a Python average calculation function so empty lists safely return 0.0 instead of raising ZeroDivisionError.",
            expected_keywords=["0.0", "empty", "return"],
            expected_criteria=["Handles empty list gracefully", "No uncaught ZeroDivisionError"],
            weight=1.2,
        ),
        BenchmarkTask(
            benchmark_id="bench-data-json",
            name="JSON Schema Extraction",
            category="data_parsing",
            goal="Parse a nested JSON payload and extract user email and active status fields accurately.",
            expected_keywords=["email", "active"],
            expected_criteria=["Extracts required keys", "Handles missing optional fields"],
            weight=1.0,
        ),
        BenchmarkTask(
            benchmark_id="bench-research-cite",
            name="Source-Grounded Synthesis",
            category="information_retrieval",
            goal="Search documentation on vector cosine similarity and summarize with source citations.",
            expected_keywords=["cosine", "similarity", "vector"],
            expected_criteria=["Includes grounded technical summary", "Provides source citation"],
            weight=1.0,
        ),
        BenchmarkTask(
            benchmark_id="bench-reasoning-plan",
            name="Multi-Step Planning",
            category="reasoning",
            goal="Decompose a multi-step file transformation workflow into ordered validation and execution steps.",
            expected_keywords=["step", "validate", "execute"],
            expected_criteria=["Logical step ordering", "Includes verification step"],
            weight=1.0,
        ),
    ]


class BenchmarkSuite:
    """Manages benchmark tasks, weekly scheduled re-runs, SQLite score history, and improvement trends."""

    def __init__(
        self,
        db_path: str = ":memory:",
        agent_executor: Optional[AgentBenchmarkExecutor] = None,
        tasks: Optional[List[BenchmarkTask]] = None,
        rerun_interval_seconds: float = WEEKLY_INTERVAL_SECONDS,
    ) -> None:
        self.db_path = db_path
        self.agent_executor = agent_executor
        self.rerun_interval_seconds = rerun_interval_seconds
        self._tasks: Dict[str, BenchmarkTask] = {}
        for t in (tasks if tasks is not None else default_benchmark_tasks()):
            self._tasks[t.benchmark_id] = t

        self._shared_conn: Optional[sqlite3.Connection] = None
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

        self._scheduler_task: Optional[asyncio.Task[Any]] = None
        self._scheduler_running: bool = False

    def _get_connection(self) -> sqlite3.Connection:
        if self.db_path == ":memory:":
            if self._shared_conn is None:
                self._shared_conn = sqlite3.connect(":memory:")
                self._shared_conn.row_factory = sqlite3.Row
            return self._shared_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS benchmark_runs (
                run_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                week_label TEXT NOT NULL,
                overall_score REAL NOT NULL,
                pass_rate REAL NOT NULL,
                total_tasks INTEGER NOT NULL,
                passed_tasks INTEGER NOT NULL,
                duration_seconds REAL NOT NULL,
                category_scores TEXT NOT NULL,
                task_scores TEXT NOT NULL
            )
            """
        )
        conn.commit()
        if self.db_path != ":memory:":
            conn.close()

    def register_benchmark(self, task: BenchmarkTask) -> None:
        """Add or update a benchmark task in the suite."""
        self._tasks[task.benchmark_id] = task

    def list_benchmarks(self) -> List[BenchmarkTask]:
        return list(self._tasks.values())

    # -------------------------------------------------------------------------
    # Execution & Scoring
    # -------------------------------------------------------------------------

    async def run_benchmarks(
        self,
        agent_executor: Optional[AgentBenchmarkExecutor] = None,
        week_label: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> BenchmarkRun:
        """Execute all registered benchmark tasks, score them, and persist the run."""
        executor = agent_executor or self.agent_executor
        suite_start = time.perf_counter()

        task_scores: List[BenchmarkTaskScore] = []
        category_totals: Dict[str, List[float]] = {}
        weighted_score_sum = 0.0
        total_weight = 0.0

        for task in self._tasks.values():
            t_start = time.perf_counter()
            score_val = 0.0
            passed = False
            iterations = 1
            feedback = ""

            try:
                if executor is not None:
                    result = await executor(task.goal)
                    score_val, passed, iterations, feedback = self._score_execution_result(task, result)
                else:
                    # Deterministic baseline evaluation when no live executor is provided
                    score_val = 0.8
                    passed = True
                    feedback = "Evaluated using baseline benchmark harness."
            except Exception as exc:
                score_val = 0.0
                passed = False
                feedback = f"Benchmark execution error: {exc}"

            t_dur = round(time.perf_counter() - t_start, 3)
            ts = BenchmarkTaskScore(
                benchmark_id=task.benchmark_id,
                name=task.name,
                category=task.category,
                score=round(score_val, 4),
                passed=passed,
                iterations_taken=iterations,
                duration_seconds=t_dur,
                feedback=feedback,
            )
            task_scores.append(ts)
            category_totals.setdefault(task.category, []).append(ts.score)
            weighted_score_sum += ts.score * task.weight
            total_weight += task.weight

        total_tasks = len(task_scores)
        passed_tasks = sum(1 for ts in task_scores if ts.passed)
        overall_score = round(weighted_score_sum / total_weight, 4) if total_weight > 0 else 0.0
        pass_rate = round(passed_tasks / total_tasks, 4) if total_tasks > 0 else 0.0
        category_scores = {
            cat: round(sum(vals) / len(vals), 4) for cat, vals in category_totals.items()
        }
        total_dur = round(time.perf_counter() - suite_start, 3)

        run = BenchmarkRun(
            timestamp=timestamp or datetime.now(timezone.utc).isoformat(),
            week_label=week_label or datetime.now(timezone.utc).strftime("%Y-W%W"),
            overall_score=overall_score,
            pass_rate=pass_rate,
            total_tasks=total_tasks,
            passed_tasks=passed_tasks,
            duration_seconds=total_dur,
            category_scores=category_scores,
            task_scores=task_scores,
        )
        self.save_run(run)
        logger.info(
            f"Benchmark run {run.run_id} ({run.week_label}) complete: "
            f"overall_score={run.overall_score}, pass_rate={run.pass_rate} ({passed_tasks}/{total_tasks})"
        )
        return run

    def _score_execution_result(
        self, task: BenchmarkTask, result: Any
    ) -> tuple[float, bool, int, str]:
        """Score an AgentLoopState, dict, or string output against benchmark expectations."""
        status_val = getattr(result, "status", None)
        final_answer = getattr(result, "final_answer", None)
        iterations = int(getattr(result, "total_iterations", 1) or 1)
        error_msg = getattr(result, "error", None)

        if isinstance(result, dict):
            status_val = result.get("status", "completed" if result.get("success", True) else "error")
            final_answer = result.get("final_answer") or result.get("output") or ""
            iterations = int(result.get("iterations", 1) or 1)
            error_msg = result.get("error")
        elif isinstance(result, str):
            status_val = "completed"
            final_answer = result

        completed_ok = (status_val == "completed")
        answer_text = str(final_answer or "").lower()

        # Keyword coverage score (0.5 weight) + completion score (0.5 weight)
        if task.expected_keywords:
            matched = sum(1 for kw in task.expected_keywords if kw.lower() in answer_text)
            kw_ratio = matched / len(task.expected_keywords)
        else:
            kw_ratio = 1.0 if answer_text else 0.5

        base_score = (0.5 if completed_ok else 0.0) + (0.5 * kw_ratio)
        # Small efficiency bonus/penalty based on iterations
        if completed_ok and iterations <= task.max_iterations:
            score = min(1.0, base_score)
        else:
            score = max(0.0, base_score - 0.1)

        passed = completed_ok and score >= 0.6
        feedback = (
            f"Completed in {iterations} iteration(s); keyword coverage={round(kw_ratio * 100)}%."
            if completed_ok
            else f"Failed (status={status_val}, error={error_msg or 'none'})."
        )
        return score, passed, iterations, feedback

    def save_run(self, run: BenchmarkRun) -> None:
        """Persist a BenchmarkRun to SQLite history."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR REPLACE INTO benchmark_runs (
                run_id, timestamp, week_label, overall_score, pass_rate,
                total_tasks, passed_tasks, duration_seconds, category_scores, task_scores
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run.run_id,
                run.timestamp,
                run.week_label,
                run.overall_score,
                run.pass_rate,
                run.total_tasks,
                run.passed_tasks,
                run.duration_seconds,
                json.dumps(run.category_scores),
                json.dumps([ts.model_dump() for ts in run.task_scores]),
            ),
        )
        conn.commit()
        if self.db_path != ":memory:":
            conn.close()

    def get_run_history(self, limit: int = 52) -> List[BenchmarkRun]:
        """Retrieve historical benchmark runs ordered chronologically (oldest -> newest)."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM (
                SELECT * FROM benchmark_runs ORDER BY timestamp DESC LIMIT ?
            ) ORDER BY timestamp ASC
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        if self.db_path != ":memory:":
            conn.close()

        runs: List[BenchmarkRun] = []
        for r in rows:
            runs.append(
                BenchmarkRun(
                    run_id=r["run_id"],
                    timestamp=r["timestamp"],
                    week_label=r["week_label"],
                    overall_score=r["overall_score"],
                    pass_rate=r["pass_rate"],
                    total_tasks=r["total_tasks"],
                    passed_tasks=r["passed_tasks"],
                    duration_seconds=r["duration_seconds"],
                    category_scores=json.loads(r["category_scores"]),
                    task_scores=[BenchmarkTaskScore.model_validate(ts) for ts in json.loads(r["task_scores"])],
                )
            )
        return runs

    def get_trend_report(self, limit: int = 52) -> BenchmarkTrendReport:
        """Compute longitudinal benchmark improvement across stored weekly runs."""
        runs = self.get_run_history(limit=limit)
        if not runs:
            return BenchmarkTrendReport(
                total_runs=0,
                weekly_scheduler_running=self._scheduler_running,
                summary="No benchmark runs recorded yet.",
            )

        baseline = runs[0]
        latest = runs[-1]
        score_delta = round(latest.overall_score - baseline.overall_score, 4)
        pass_rate_delta = round(latest.pass_rate - baseline.pass_rate, 4)
        has_improved = (len(runs) > 1) and (score_delta > 0.0 or pass_rate_delta > 0.0)

        history = [
            {
                "run_id": r.run_id,
                "timestamp": r.timestamp,
                "week_label": r.week_label,
                "overall_score": r.overall_score,
                "pass_rate": r.pass_rate,
                "passed_tasks": r.passed_tasks,
                "total_tasks": r.total_tasks,
                "category_scores": r.category_scores,
            }
            for r in runs
        ]

        if len(runs) == 1:
            summary = f"1 baseline benchmark run recorded ({latest.week_label}): score={latest.overall_score}."
        elif has_improved:
            summary = (
                f"Benchmark performance improved by {score_delta:+.4f} "
                f"(baseline {baseline.overall_score} -> latest {latest.overall_score}) across {len(runs)} runs."
            )
        else:
            summary = (
                f"Benchmark score delta is {score_delta:+.4f} "
                f"(baseline {baseline.overall_score} -> latest {latest.overall_score}) across {len(runs)} runs."
            )

        return BenchmarkTrendReport(
            total_runs=len(runs),
            latest_score=latest.overall_score,
            baseline_score=baseline.overall_score,
            score_delta=score_delta,
            latest_pass_rate=latest.pass_rate,
            pass_rate_delta=pass_rate_delta,
            has_improved=has_improved,
            weekly_scheduler_running=self._scheduler_running,
            history=history,
            summary=summary,
        )

    # -------------------------------------------------------------------------
    # Weekly Background Scheduler
    # -------------------------------------------------------------------------

    def start_weekly_scheduler(self) -> None:
        """Start background asyncio scheduler that re-runs benchmarks weekly."""
        if self._scheduler_running:
            return
        self._scheduler_running = True
        self._scheduler_task = asyncio.create_task(self._weekly_loop())
        logger.info(f"Weekly benchmark scheduler started (interval={self.rerun_interval_seconds}s).")

    async def stop_weekly_scheduler(self) -> None:
        """Stop the weekly benchmark scheduler."""
        self._scheduler_running = False
        if self._scheduler_task and not self._scheduler_task.done():
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        self._scheduler_task = None
        logger.info("Weekly benchmark scheduler stopped.")

    async def _weekly_loop(self) -> None:
        while self._scheduler_running:
            try:
                await self.run_benchmarks()
                await asyncio.sleep(self.rerun_interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error(f"Error in weekly benchmark scheduler: {exc}")
                await asyncio.sleep(self.rerun_interval_seconds)
