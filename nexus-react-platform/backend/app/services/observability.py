"""Observability, Telemetry, and Prometheus Metrics Service."""

from __future__ import annotations
import time
from typing import Any
from pydantic import BaseModel, Field


class SystemMetrics(BaseModel):
    total_runs: int = 0
    completed_runs: int = 0
    degraded_runs: int = 0
    failed_runs: int = 0
    active_runs: int = 0
    total_tokens_burned: int = 0
    total_cost_usd: float = 0.0
    degradation_level_counts: dict[str, int] = Field(default_factory=lambda: {
        "LEVEL_0_NOMINAL": 0,
        "LEVEL_1_RETRY": 0,
        "LEVEL_2_FALLBACK": 0,
        "LEVEL_3_SIMPLIFY": 0,
        "LEVEL_4_PARTIAL": 0,
    })


class ObservabilityService:
    """Collects runtime telemetry and outputs Prometheus-compliant metrics."""

    def __init__(self) -> None:
        self.metrics = SystemMetrics()
        self.start_time = time.time()

    def record_run_start(self) -> None:
        self.metrics.total_runs += 1
        self.metrics.active_runs += 1

    def record_run_finish(
        self,
        status: str,
        degradation_level: str,
        tokens: int,
        cost: float,
    ) -> None:
        self.metrics.active_runs = max(0, self.metrics.active_runs - 1)
        self.metrics.total_tokens_burned += tokens
        self.metrics.total_cost_usd += cost

        if status == "COMPLETED":
            self.metrics.completed_runs += 1
        elif status == "DEGRADED_PARTIAL":
            self.metrics.degraded_runs += 1
        else:
            self.metrics.failed_runs += 1

        if degradation_level in self.metrics.degradation_level_counts:
            self.metrics.degradation_level_counts[degradation_level] += 1

    def get_system_health(self) -> dict[str, Any]:
        uptime_seconds = round(time.time() - self.start_time, 1)
        return {
            "status": "healthy",
            "service": "NEXUS-ReAct Planning Agent Platform",
            "uptime_seconds": uptime_seconds,
            "active_runs": self.metrics.active_runs,
            "total_runs": self.metrics.total_runs,
            "success_rate": round(
                (self.metrics.completed_runs + self.metrics.degraded_runs)
                / max(1, self.metrics.total_runs) * 100,
                1,
            ),
        }

    def generate_prometheus_metrics(self) -> str:
        """Format metrics into standard Prometheus exposition format."""
        lines = [
            "# HELP nexus_agent_runs_total Total agent runs initiated",
            "# TYPE nexus_agent_runs_total counter",
            f"nexus_agent_runs_total {self.metrics.total_runs}",
            "",
            "# HELP nexus_agent_runs_completed_total Completed runs",
            "# TYPE nexus_agent_runs_completed_total counter",
            f"nexus_agent_runs_completed_total {self.metrics.completed_runs}",
            "",
            "# HELP nexus_agent_runs_degraded_total Degraded partial runs",
            "# TYPE nexus_agent_runs_degraded_total counter",
            f"nexus_agent_runs_degraded_total {self.metrics.degraded_runs}",
            "",
            "# HELP nexus_agent_active_runs Current runs in-flight",
            "# TYPE nexus_agent_active_runs gauge",
            f"nexus_agent_active_runs {self.metrics.active_runs}",
            "",
            "# HELP nexus_agent_tokens_burned_total Total LLM tokens used",
            "# TYPE nexus_agent_tokens_burned_total counter",
            f"nexus_agent_tokens_burned_total {self.metrics.total_tokens_burned}",
            "",
            "# HELP nexus_agent_cost_usd_total Estimated cost in USD",
            "# TYPE nexus_agent_cost_usd_total counter",
            f"nexus_agent_cost_usd_total {self.metrics.total_cost_usd:.6f}",
        ]

        for lvl, cnt in self.metrics.degradation_level_counts.items():
            lines.append(f'nexus_agent_degradation_count{{level="{lvl}"}} {cnt}')

        return "\n".join(lines) + "\n"


default_observability_service = ObservabilityService()
