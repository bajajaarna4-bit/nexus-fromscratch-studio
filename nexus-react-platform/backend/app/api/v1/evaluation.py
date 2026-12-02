"""Benchmark Suite, Critic Evaluation, and High-Reward Trajectory Distillation."""

from __future__ import annotations
import json
from typing import Annotated, Any
from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from backend.app.api.deps import CurrentUser, get_current_user
from backend.app.schemas.agent_state import AgentTaskConfig, AgentTaskRequest
from backend.app.services.orchestrator import default_orchestrator

router = APIRouter(prefix="/evaluation", tags=["Evaluation & Trajectory Learning"])


# Standard Benchmark Suite with Ground-Truth answers
BENCHMARK_TASKS: list[dict[str, Any]] = [
    {
        "benchmark_id": "bmk-01-sales-math",
        "category": "Data Analysis & Math",
        "goal": "Analyze quarterly sales dataset, compute Q4 total global revenue, and summarize regional performance.",
        "ground_truth_contains": ["55,900,000", "19.5M", "23.6M"],
        "max_iterations": 4,
        "expected_tools": ["dataset_query", "math_calculator"],
    },
    {
        "benchmark_id": "bmk-02-demographic-research",
        "category": "Multi-Hop Research & Grounding",
        "goal": "Determine population demographic delta between Metropolis Alpha and Cyberia Prime between 2024 and 2026.",
        "ground_truth_contains": ["180,000", "270,000", "90,000"],
        "max_iterations": 3,
        "expected_tools": ["knowledge_search"],
    },
    {
        "benchmark_id": "bmk-03-graceful-degradation",
        "category": "Fault-Tolerance & Degradation Ladder",
        "goal": "Execute complex statistical simulation on external server.",
        "ground_truth_contains": ["42.15", "Analytical Approximation"],
        "max_iterations": 3,
        "expected_tools": ["python_code_runner", "math_calculator"],
        "force_degrade": True,
    },
]


class RunBenchmarkRequest(BaseModel):
    benchmark_id: str | None = None  # None runs all


@router.get("/benchmarks")
async def list_benchmarks(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[dict[str, Any]]:
    """List planning benchmark tasks with ground truth criteria."""
    return BENCHMARK_TASKS


@router.post("/benchmarks/run")
async def execute_benchmarks(
    payload: RunBenchmarkRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Execute selected or all benchmarks through the ReAct engine."""
    targets = [b for b in BENCHMARK_TASKS if payload.benchmark_id is None or b["benchmark_id"] == payload.benchmark_id]
    results = []

    for b in targets:
        req = AgentTaskRequest(
            task_id=f"bmk-run-{b['benchmark_id']}",
            goal=b["goal"],
            context={"force_degrade": b.get("force_degrade", False)},
            config=AgentTaskConfig(max_iterations=b["max_iterations"]),
        )
        # Execute task through engine
        res = await default_orchestrator.engine.execute_task(req)
        # Verify ground truth
        matched = all(term.lower() in res.final_answer.lower() for term in b["ground_truth_contains"])
        results.append({
            "benchmark_id": b["benchmark_id"],
            "category": b["category"],
            "status": res.status,
            "passed": matched,
            "confidence": res.confidence,
            "iterations": res.total_iterations,
            "duration_seconds": res.total_duration_seconds,
            "degradation_level": res.degradation_level.value,
        })

    pass_count = sum(1 for r in results if r["passed"])
    return {
        "benchmarks_executed": len(results),
        "passed_count": pass_count,
        "success_rate_percent": round((pass_count / max(1, len(results))) * 100, 1),
        "results": results,
    }


@router.get("/trajectories")
async def get_high_reward_trajectories(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    min_confidence: float = 0.90,
) -> list[dict[str, Any]]:
    """Fetch high-reward agent trajectories for distillation and few-shot examples."""
    runs = default_orchestrator.list_runs()
    high_reward = [r for r in runs if r.confidence >= min_confidence]
    return [
        {
            "task_id": r.task_id,
            "status": r.status,
            "confidence": r.confidence,
            "iterations": r.total_iterations,
            "cost_usd": r.total_cost_usd,
            "step_count": len(r.trace),
            "final_answer_preview": r.final_answer[:120] + "...",
        }
        for r in high_reward
    ]


@router.get("/export-training-data")
async def export_training_trajectories(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    format_type: str = "sft",  # "sft" or "dpo"
) -> PlainTextResponse:
    """Export trajectories as SFT or DPO JSONL for LLM fine-tuning and agent self-improvement."""
    runs = default_orchestrator.list_runs()
    jsonl_lines = []

    for r in runs:
        if format_type == "sft":
            # Supervised Fine-Tuning Format
            sft_entry = {
                "task_id": r.task_id,
                "system_prompt": "You are NEXUS-ReAct, an autonomous planning agent.",
                "goal": r.task_id,
                "trajectory": [
                    {
                        "step": t.step_index,
                        "thought": t.thought.model_dump() if t.thought else None,
                        "action": t.action.model_dump() if t.action else None,
                        "observation": t.observation,
                        "reflection": t.reflection.model_dump() if t.reflection else None,
                    }
                    for t in r.trace
                ],
                "final_answer": r.final_answer,
                "reward_score": r.confidence,
            }
            jsonl_lines.append(json.dumps(sft_entry))
        else:
            # Direct Preference Optimization Format
            dpo_entry = {
                "prompt": f"Solve goal: {r.task_id}",
                "chosen": r.final_answer,
                "rejected": "Incomplete unverified response with missing tool grounding.",
                "reward_margin": round(r.confidence - 0.3, 2),
            }
            jsonl_lines.append(json.dumps(dpo_entry))

    return PlainTextResponse("\n".join(jsonl_lines), media_type="application/x-ndjson")
