from __future__ import annotations

from typing import Any, Dict, List

from backend.app.domain.enums import PartialFailurePolicy, RiskLevel
from backend.app.domain.schemas import DAGDefinition, DAGEdgeSchema, DAGNodeSchema
from backend.app.llm.interface import (
    LLMAdjudicationResult,
    LLMPlanResult,
    LLMProvider,
    LLMUsage,
)


class MockLLMProvider(LLMProvider):
    """Deterministic offline LLM provider for testing, demos, and air-gapped execution."""

    async def plan_dag(
        self,
        goal: str,
        available_capabilities: List[str],
        context: Dict[str, Any] | None = None,
    ) -> LLMPlanResult:
        goal_lower = goal.lower()

        if "competitor" in goal_lower or "sales" in goal_lower or "report" in goal_lower:
            nodes = [
                DAGNodeSchema(
                    node_id="search_competitors",
                    capability="web.search",
                    inputs={"query": f"competitor analysis: {goal}"},
                    dependencies=[],
                    risk_level=RiskLevel.LOW,
                ),
                DAGNodeSchema(
                    node_id="pull_sales_data",
                    capability="db.query",
                    inputs={"query_type": "quarterly_enterprise_sales"},
                    dependencies=[],
                    risk_level=RiskLevel.MEDIUM,
                ),
                DAGNodeSchema(
                    node_id="calculate_growth",
                    capability="data.calc",
                    inputs={"expression": "((14200000 - 9800000) / 9800000) * 100"},
                    dependencies=["pull_sales_data"],
                    risk_level=RiskLevel.LOW,
                ),
                DAGNodeSchema(
                    node_id="draft_report",
                    capability="doc.generate",
                    inputs={
                        "title": "Competitor & Sales Intelligence Report",
                        "sections": [
                            {"heading": "Competitor Landscape", "source": "search_competitors"},
                            {"heading": "Sales Growth", "source": "calculate_growth"},
                        ],
                    },
                    dependencies=["search_competitors", "calculate_growth"],
                    risk_level=RiskLevel.LOW,
                ),
                DAGNodeSchema(
                    node_id="email_draft",
                    capability="comm.email.draft",
                    inputs={
                        "recipient": "exec@nexus.local",
                        "subject": "Competitor & Sales Report",
                        "body": "Please review the attached intelligence report.",
                    },
                    dependencies=["draft_report"],
                    risk_level=RiskLevel.LOW,
                ),
                DAGNodeSchema(
                    node_id="email_send",
                    capability="comm.email.send",
                    inputs={"draft_id": "draft_msg_987"},
                    dependencies=["email_draft"],
                    risk_level=RiskLevel.CRITICAL,
                ),
            ]
            edges = [
                DAGEdgeSchema(source="pull_sales_data", target="calculate_growth"),
                DAGEdgeSchema(source="search_competitors", target="draft_report"),
                DAGEdgeSchema(source="calculate_growth", target="draft_report"),
                DAGEdgeSchema(source="draft_report", target="email_draft"),
                DAGEdgeSchema(source="email_draft", target="email_send"),
            ]
        else:
            # Generic 2-step capability DAG
            cap1 = "web.search" if "web.search" in available_capabilities else available_capabilities[0]
            cap2 = "doc.summarize" if "doc.summarize" in available_capabilities else cap1
            nodes = [
                DAGNodeSchema(
                    node_id="gather_info",
                    capability=cap1,
                    inputs={"query": goal},
                    dependencies=[],
                    risk_level=RiskLevel.LOW,
                ),
                DAGNodeSchema(
                    node_id="synthesize_result",
                    capability=cap2,
                    inputs={"text": f"Synthesize findings for: {goal}"},
                    dependencies=["gather_info"],
                    risk_level=RiskLevel.LOW,
                ),
            ]
            edges = [DAGEdgeSchema(source="gather_info", target="synthesize_result")]

        dag = DAGDefinition(
            nodes=nodes,
            edges=edges,
            partial_failure_policy=PartialFailurePolicy.FAIL_FAST,
        )
        return LLMPlanResult(
            dag=dag,
            rationale=f"Deterministic MockLLM planned {len(nodes)}-node DAG for goal: '{goal}'",
            usage=LLMUsage(prompt_tokens=120, completion_tokens=240, cost_usd=0.0, model="mock-nexus-v1"),
        )

    async def replan_subdag(
        self,
        goal: str,
        failed_node_id: str,
        error_reason: str,
        remaining_nodes: List[Dict[str, Any]],
        available_capabilities: List[str],
    ) -> LLMPlanResult:
        # Replace failed node with a fallback summarization/recovery node
        fallback_cap = "doc.summarize" if "doc.summarize" in available_capabilities else available_capabilities[0]
        recovery_node = DAGNodeSchema(
            node_id=f"{failed_node_id}_recovered",
            capability=fallback_cap,
            inputs={"text": f"Recovered fallback for {failed_node_id} after error: {error_reason}"},
            dependencies=[],
            risk_level=RiskLevel.LOW,
        )
        return LLMPlanResult(
            dag=DAGDefinition(nodes=[recovery_node], edges=[]),
            rationale=f"Replanned sub-DAG replacing failed node '{failed_node_id}' with '{recovery_node.node_id}'",
            usage=LLMUsage(prompt_tokens=80, completion_tokens=110, cost_usd=0.0, model="mock-nexus-v1"),
        )

    async def adjudicate_conflict(
        self,
        question: str,
        candidate_a: Dict[str, Any],
        candidate_b: Dict[str, Any],
    ) -> LLMAdjudicationResult:
        # Deterministic scoring: prefer candidate with more non-empty fields or higher stated confidence
        conf_a = float(candidate_a.get("confidence", 0.5))
        conf_b = float(candidate_b.get("confidence", 0.5))
        if conf_a >= conf_b:
            return LLMAdjudicationResult(
                chosen_candidate="a",
                confidence=round(max(0.75, conf_a), 2),
                rationale=f"Candidate A selected based on higher reliability/confidence ({conf_a} >= {conf_b}).",
                usage=LLMUsage(prompt_tokens=60, completion_tokens=40, cost_usd=0.0, model="mock-nexus-v1"),
            )
        return LLMAdjudicationResult(
            chosen_candidate="b",
            confidence=round(max(0.75, conf_b), 2),
            rationale=f"Candidate B selected based on higher reliability/confidence ({conf_b} > {conf_a}).",
            usage=LLMUsage(prompt_tokens=60, completion_tokens=40, cost_usd=0.0, model="mock-nexus-v1"),
        )
