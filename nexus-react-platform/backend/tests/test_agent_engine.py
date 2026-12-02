"""Unit tests verifying the ReAct Planning Agent State Machine and Engine."""

import pytest
from backend.app.agent.engine import ReActAgentEngine
from backend.app.schemas.agent_state import (
    AgentTaskConfig,
    AgentTaskRequest,
    DegradationLevel,
)
from backend.app.tools.calculator import CalculatorTool
from backend.app.tools.code_sandbox import PythonCodeRunnerTool
from backend.app.tools.http_fetch import HttpFetchTool


@pytest.mark.asyncio
async def test_react_engine_nominal_flow():
    """Verify standard multi-step Observe -> Think -> Act -> Reflect loop succeeds."""
    engine = ReActAgentEngine()
    req = AgentTaskRequest(
        task_id="test-nominal-001",
        goal="Analyze quarterly sales and compute total revenue for Q4.",
        config=AgentTaskConfig(max_iterations=10, max_wall_clock_timeout_seconds=30.0),
    )
    result = await engine.execute_task(req)

    assert result.status == "COMPLETED"
    assert result.total_iterations >= 2
    assert result.total_tool_calls >= 1
    assert result.confidence >= 0.90
    assert "55,900,000" in result.final_answer or "Sales" in result.final_answer
    assert len(result.trace) >= 2
    # Verify each trace step has proper states
    states = [trace.state.value for trace in result.trace]
    assert "FINISH" in states or any(t.thought for t in result.trace)


@pytest.mark.asyncio
async def test_react_engine_self_critique_catch():
    """Verify that a hallucinated or unverified answer is caught by the Critic and replanned."""
    engine = ReActAgentEngine()
    req = AgentTaskRequest(
        task_id="test-critique-002",
        goal="Determine population demographic delta between Metropolis Alpha and Cyberia Prime.",
        context={"force_bad_first_step": True},
        config=AgentTaskConfig(max_iterations=10, critic_threshold=0.75),
    )
    result = await engine.execute_task(req)

    assert result.status == "COMPLETED"
    # Replan was triggered because of initial critique rejection
    assert result.total_iterations >= 2
    assert "Metropolis Alpha" in result.final_answer
    assert "Cyberia Prime" in result.final_answer


@pytest.mark.asyncio
async def test_react_engine_graceful_degradation_ladder():
    """Verify that forced tool failure triggers the 4-tier degradation ladder."""
    engine = ReActAgentEngine()
    req = AgentTaskRequest(
        task_id="test-degrade-003",
        goal="Execute complex statistical simulation on external server.",
        context={"force_degrade": True},
        config=AgentTaskConfig(max_iterations=5, max_token_budget=10000),
    )
    result = await engine.execute_task(req)

    # Must complete safely through graceful degradation (Never crash!)
    assert result.status in ("COMPLETED", "DEGRADED_PARTIAL")
    assert result.degradation_level in (
        DegradationLevel.LEVEL_2_FALLBACK,
        DegradationLevel.LEVEL_3_SIMPLIFY,
        DegradationLevel.LEVEL_4_PARTIAL,
    )
    assert len(result.final_answer) > 0


@pytest.mark.asyncio
async def test_sandboxed_python_code_runner_blocks_os_import():
    """Verify AST security checker blocks prohibited modules and reflection."""
    tool = PythonCodeRunnerTool()
    
    # 1. Attempt OS import
    res1 = await tool.execute({"code": "import os\nos.system('dir')"})
    assert res1["success"] is False
    assert "forbidden module 'os'" in res1["error"]

    # 2. Attempt subprocess
    res2 = await tool.execute({"code": "import subprocess\nsubprocess.run(['ls'])"})
    assert res2["success"] is False
    assert "forbidden module 'subprocess'" in res2["error"]

    # 3. Legitimate math/data code works
    res3 = await tool.execute({"code": "nums = [1, 2, 3, 4, 5]\nresult = sum(nums) * 2\nprint(f'Computed {result}')"})
    assert res3["success"] is True
    assert res3["result_variable"] == 30
    assert "Computed 30" in res3["stdout"]


@pytest.mark.asyncio
async def test_math_calculator_evaluates_correctly():
    """Verify arithmetic evaluation."""
    calc = CalculatorTool()
    res = await calc.execute({"expression": "sqrt(144) + 10 * 5"})
    assert res["result"] == 62


@pytest.mark.asyncio
async def test_http_fetch_blocks_ssrf():
    """Verify SSRF defense stops localhost and private network access."""
    fetcher = HttpFetchTool()
    res = await fetcher.execute({"url": "http://127.0.0.1:8000/internal-secrets"})
    assert res["success"] is False
    assert "Security Policy Blocked" in res["error"]
