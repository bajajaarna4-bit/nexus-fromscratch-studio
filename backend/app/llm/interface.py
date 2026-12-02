from __future__ import annotations

import abc
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from backend.app.domain.schemas import DAGDefinition


class LLMUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    model: str = "mock-nexus-v1"


class LLMPlanResult(BaseModel):
    dag: DAGDefinition
    rationale: str
    usage: LLMUsage = Field(default_factory=LLMUsage)


class LLMAdjudicationResult(BaseModel):
    chosen_candidate: str  # "a" or "b"
    confidence: float
    rationale: str
    usage: LLMUsage = Field(default_factory=LLMUsage)


class LLMProvider(abc.ABC):
    """Provider-agnostic interface for planning, replanning, and conflict adjudication."""

    @abc.abstractmethod
    async def plan_dag(
        self,
        goal: str,
        available_capabilities: List[str],
        context: Dict[str, Any] | None = None,
    ) -> LLMPlanResult:
        raise NotImplementedError

    @abc.abstractmethod
    async def replan_subdag(
        self,
        goal: str,
        failed_node_id: str,
        error_reason: str,
        remaining_nodes: List[Dict[str, Any]],
        available_capabilities: List[str],
    ) -> LLMPlanResult:
        raise NotImplementedError

    @abc.abstractmethod
    async def adjudicate_conflict(
        self,
        question: str,
        candidate_a: Dict[str, Any],
        candidate_b: Dict[str, Any],
    ) -> LLMAdjudicationResult:
        raise NotImplementedError
