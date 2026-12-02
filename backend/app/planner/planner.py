from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from backend.app.domain.schemas import DAGDefinition
from backend.app.llm.interface import LLMPlanResult, LLMProvider
from backend.app.llm.providers import get_llm_provider
from backend.app.planner.validator import DAGValidationError, DAGValidator


class ReplanLimitExceeded(Exception):
    pass


class DAGPlannerService:
    """Converts natural-language goals into validated capability DAGs and handles bounded replanning."""

    def __init__(
        self,
        llm: Optional[LLMProvider] = None,
        max_replans: int = 2,
    ) -> None:
        self.llm = llm or get_llm_provider()
        self.max_replans = max_replans

    async def plan(
        self,
        goal: str,
        known_capabilities: Set[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> LLMPlanResult:
        plan_res = await self.llm.plan_dag(
            goal=goal,
            available_capabilities=sorted(known_capabilities),
            context=context,
        )
        DAGValidator.validate(plan_res.dag, known_capabilities=known_capabilities)
        return plan_res

    async def replan(
        self,
        goal: str,
        failed_node_id: str,
        error_reason: str,
        remaining_nodes: List[Dict[str, Any]],
        known_capabilities: Set[str],
        current_replan_count: int,
    ) -> LLMPlanResult:
        if current_replan_count >= self.max_replans:
            raise ReplanLimitExceeded(
                f"Maximum replanning limit ({self.max_replans}) reached for workflow"
            )
        plan_res = await self.llm.replan_subdag(
            goal=goal,
            failed_node_id=failed_node_id,
            error_reason=error_reason,
            remaining_nodes=remaining_nodes,
            available_capabilities=sorted(known_capabilities),
        )
        DAGValidator.validate(plan_res.dag, known_capabilities=known_capabilities)
        return plan_res
