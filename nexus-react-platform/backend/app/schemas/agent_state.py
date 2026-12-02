"""Strict Pydantic v2 schemas for the ReAct Planning Agent State Machine."""

from __future__ import annotations
from enum import Enum
from typing import Any
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field


class AgentState(str, Enum):
    """Explicit states of the ReAct autonomous planning loop."""
    OBSERVE = "OBSERVE"
    THINK = "THINK"
    ACT = "ACT"
    REFLECT = "REFLECT"
    FINISH = "FINISH"
    DEGRADE = "DEGRADE"


class DegradationLevel(str, Enum):
    """The 4-tier Graceful Degradation Ladder."""
    LEVEL_0_NOMINAL = "LEVEL_0_NOMINAL"       # Healthy nominal execution
    LEVEL_1_RETRY = "LEVEL_1_RETRY"           # Exponential backoff + jitter retry
    LEVEL_2_FALLBACK = "LEVEL_2_FALLBACK"     # Switch tool or fallback LLM provider
    LEVEL_3_SIMPLIFY = "LEVEL_3_SIMPLIFY"     # Simplify plan / prune secondary sub-goals
    LEVEL_4_PARTIAL = "LEVEL_4_PARTIAL"       # Deliver best partial answer with diagnostic report


class SubGoalStatus(str, Enum):
    """Lifecycle status for planned sub-goals."""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class ActionType(str, Enum):
    """Types of actions output during the THINK phase."""
    TOOL_CALL = "TOOL_CALL"
    FINISH = "FINISH"
    SIMPLIFY_PLAN = "SIMPLIFY_PLAN"
    ASK_CLARIFICATION = "ASK_CLARIFICATION"


class StrictBaseModel(BaseModel):
    """Base schema enforcing Pydantic v2 strict typing."""
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )


class SubGoal(StrictBaseModel):
    """An individual sub-goal decomposed by the planner."""
    id: str = Field(..., description="Unique sub-goal identifier, e.g. 'sg_1'")
    description: str = Field(..., description="Actionable objective for this sub-goal")
    status: SubGoalStatus = Field(default=SubGoalStatus.PENDING)
    result_summary: str = Field(default="", description="Key findings once completed")


class ActionCall(StrictBaseModel):
    """Concrete tool invocation or terminal completion produced by THINK."""
    action_type: ActionType = Field(default=ActionType.TOOL_CALL)
    tool_name: str | None = Field(default=None, description="Name of tool to execute")
    arguments: dict[str, Any] = Field(default_factory=dict, description="JSON arguments for tool")
    rationale: str = Field(..., description="Why this action was selected")
    final_answer: str | None = Field(default=None, description="Final response if action_type=FINISH")


class PlanOutput(StrictBaseModel):
    """Structured plan emitted by the LLM in the THINK phase."""
    goal_analysis: str = Field(..., description="Assessment of current progress towards overall goal")
    sub_goals: list[SubGoal] = Field(default_factory=list, description="Ordered plan sub-goals")
    next_action: ActionCall = Field(..., description="The next action to execute")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Calibrated confidence 0.0 to 1.0")
    estimated_remaining_steps: int = Field(default=1, ge=0)


class CriticEvaluation(StrictBaseModel):
    """Multi-dimensional evaluation produced during the REFLECT phase."""
    correctness: float = Field(..., ge=0.0, le=1.0, description="Execution accuracy and lack of errors")
    completeness: float = Field(..., ge=0.0, le=1.0, description="Goal coverage and depth")
    grounding: float = Field(..., ge=0.0, le=1.0, description="Factuality and grounding in tool outputs")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Weighted composite score")
    passed: bool = Field(..., description="True if composite score >= threshold")
    feedback: str = Field(..., description="Actionable critique or replanning directive")
    force_replan: bool = Field(default=False, description="Whether critic mandates a replan")


class StepTrace(StrictBaseModel):
    """Immutable persistent record of a single step within an execution trajectory."""
    step_index: int = Field(..., ge=1)
    state: AgentState
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    latency_ms: float = Field(default=0.0, ge=0.0)
    tokens_used: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    thought: PlanOutput | None = Field(default=None)
    action: ActionCall | None = Field(default=None)
    observation: dict[str, Any] | None = Field(default=None)
    reflection: CriticEvaluation | None = Field(default=None)
    degradation_level: DegradationLevel = Field(default=DegradationLevel.LEVEL_0_NOMINAL)
    status_message: str = Field(default="")


class AgentTaskConfig(StrictBaseModel):
    """Budget and execution controls for an agent run."""
    max_iterations: int = Field(default=10, ge=1, le=50)
    max_token_budget: int = Field(default=50000, ge=1000)
    max_wall_clock_timeout_seconds: float = Field(default=120.0, ge=5.0)
    max_tool_calls: int = Field(default=15, ge=1)
    critic_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    stall_detection_window: int = Field(default=3, ge=2)
    auto_degrade: bool = Field(default=True)


class AgentTaskRequest(StrictBaseModel):
    """Input payload to initiate an autonomous agent run."""
    task_id: str = Field(...)
    goal: str = Field(..., min_length=3)
    context: dict[str, Any] = Field(default_factory=dict)
    config: AgentTaskConfig = Field(default_factory=AgentTaskConfig)
    attached_dataset_ids: list[str] = Field(default_factory=list)


class AgentExecutionResult(StrictBaseModel):
    """Final outcome and full trajectory telemetry of an agent execution."""
    task_id: str
    status: str  # "COMPLETED", "DEGRADED_PARTIAL", "TIMED_OUT", "STALL_TERMINATED", "FAILED"
    final_answer: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    sub_goals: list[SubGoal] = Field(default_factory=list)
    total_iterations: int = Field(default=0, ge=0)
    total_tool_calls: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    total_cost_usd: float = Field(default=0.0, ge=0.0)
    total_duration_seconds: float = Field(default=0.0, ge=0.0)
    degradation_level: DegradationLevel = Field(default=DegradationLevel.LEVEL_0_NOMINAL)
    degradation_history: list[dict[str, Any]] = Field(default_factory=list)
    trace: list[StepTrace] = Field(default_factory=list)
    missing_elements: list[str] = Field(default_factory=list)
    explanation_of_partial: str = Field(default="")
