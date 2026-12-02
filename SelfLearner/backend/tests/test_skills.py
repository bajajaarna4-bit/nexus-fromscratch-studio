"""Comprehensive unit tests for SelfLearner Skill Library:
- Skill models, metrics, and versioning.
- Docker/isolated sandbox pre-save test validation (passing & failing).
- Semantic vector storage and retrieval by natural language description.
- Version upgrades (v1 -> v2) and rejection of versions with failing tests.
- Automatic rollback on success rate degradation.
- Manual rollback to previous stable versions.
- Skill registry integration and agent loop extraction hook.
"""

import inspect
import sys
import unittest
from pathlib import Path
from typing import Any, Coroutine, Dict, List, TypeVar

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.agent.loop import AgentLoop, AgentLoopState, StepRecord
from app.agent.providers import LLMResponse, MockLLMProvider, ToolCall
from app.agent.tools import ToolRegistry
from app.memory.manager import MemoryManager
from app.skills.extractor import SkillExtractor
from app.skills.library import SkillLibrary, SkillValidationError
from app.skills.models import (
    ExtractedSkillCandidate,
    RollbackRecord,
    Skill,
    SkillExecutionResult,
    SkillTestResult,
    SkillVersion,
)
from app.skills.registry import LearnedSkill, SkillRegistry
from app.skills.sandbox_runner import SkillSandboxRunner
from app.skills.vector_store import SkillVectorStore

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
        except Exception as e:
            stack.pop()
            exc = e
            if not stack:
                raise
    return val


class AsyncTestMixin:
    """Helper mixin to execute asynchronous coroutines synchronously in unittest."""

    @staticmethod
    def run_async(coro: Coroutine[Any, Any, T]) -> T:
        return run_coroutine_sync(coro)


class TestSkillModels(unittest.TestCase):
    """Test core skill models, metric tracking, and version representations."""

    def test_skill_version_metrics(self) -> None:
        ver = SkillVersion(
            version=1,
            code="def execute(inputs): return {'status': 'ok'}",
            tests="import unittest\nclass T(unittest.TestCase):\n def test_1(self): pass",
        )
        self.assertEqual(ver.version, 1)
        self.assertEqual(ver.success_rate, 1.0)
        self.assertEqual(ver.invocations_count, 0)

        # Run 1: success
        ver.record_run(True)
        self.assertEqual(ver.invocations_count, 1)
        self.assertEqual(ver.success_rate, 1.0)

        # Run 2: failure
        ver.record_run(False)
        self.assertEqual(ver.invocations_count, 2)
        self.assertEqual(ver.success_rate, 0.5)

    def test_skill_current_and_overall_metrics(self) -> None:
        v1 = SkillVersion(version=1, code="c1", tests="t1", invocations_count=10, success_count=10, success_rate=1.0)
        v2 = SkillVersion(version=2, code="c2", tests="t2", invocations_count=5, success_count=4, success_rate=0.8)

        skill = Skill(
            id="test-skill-1",
            name="calculate_discount",
            description="Computes volume discount",
            active_version=2,
            versions={1: v1, 2: v2},
        )

        self.assertEqual(skill.current.version, 2)
        self.assertEqual(skill.total_invocations, 15)
        self.assertAlmostEqual(skill.overall_success_rate, 14 / 15, places=3)


class TestSkillSandboxRunner(unittest.TestCase):
    """Test sandbox execution runner for test validation and isolated skill execution."""

    def setUp(self) -> None:
        self.runner = SkillSandboxRunner()

    def test_passing_unit_tests(self) -> None:
        code = """
def execute(inputs: dict) -> dict:
    val = inputs.get("val", 0)
    return {"doubled": val * 2, "status": "success"}
"""
        tests = """
import unittest

class DoublerTest(unittest.TestCase):
    def test_doubles_integer(self):
        res = execute({"val": 5})
        self.assertEqual(res["doubled"], 10)

    def test_zero(self):
        res = execute({"val": 0})
        self.assertEqual(res["doubled"], 0)
"""
        res: SkillTestResult = self.runner.run_skill_tests(code=code, tests=tests)
        self.assertTrue(res.passed, f"Tests should pass: {res.stderr}")
        self.assertEqual(res.exit_code, 0)

    def test_failing_unit_tests_detected(self) -> None:
        code = """
def execute(inputs: dict) -> dict:
    return {"wrong": 999}
"""
        tests = """
import unittest

class BadTest(unittest.TestCase):
    def test_expects_10(self):
        res = execute({})
        self.assertEqual(res.get("wrong"), 10)  # Will fail assertion
"""
        res: SkillTestResult = self.runner.run_skill_tests(code=code, tests=tests)
        self.assertFalse(res.passed)
        self.assertNotEqual(res.exit_code, 0)
        self.assertIsNotNone(res.error_message)

    def test_execute_skill_in_sandbox(self) -> None:
        code = """
def execute(inputs: dict) -> dict:
    items = inputs.get("items", [])
    return {"total": sum(items), "count": len(items)}
"""
        res: SkillExecutionResult = self.runner.execute_skill(
            code=code,
            inputs={"items": [10, 20, 30]},
            skill_name="sum_items",
        )
        self.assertTrue(res.success)
        self.assertEqual(res.output, {"total": 60, "count": 3})


class TestSkillExtractor(AsyncTestMixin, unittest.TestCase):
    """Test deterministic and LLM-assisted skill extraction from working task code."""

    def setUp(self) -> None:
        self.extractor = SkillExtractor()

    def test_deterministic_extraction_from_function(self) -> None:
        task_goal = "Calculate compound interest for investments"
        working_code = """
def calculate_compound_interest(principal: float, rate: float, years: int) -> float:
    \"\"\"Calculate accumulated compound interest over years.\"\"\"
    return round(principal * ((1.0 + rate) ** years), 2)
"""
        candidate: ExtractedSkillCandidate = self.run_async(
            self.extractor.extract_skill(task_goal=task_goal, code=working_code)
        )

        self.assertEqual(candidate.name, "calculate_compound_interest")
        self.assertIn("compound interest", candidate.description.lower())
        self.assertIn("principal", candidate.input_schema["properties"])
        self.assertIn("rate", candidate.input_schema["properties"])
        self.assertIn("years", candidate.input_schema["properties"])
        self.assertIn("def execute(", candidate.code)
        self.assertIn("unittest.TestCase", candidate.tests)

        # Verify candidate tests execute cleanly inside sandbox runner
        runner = SkillSandboxRunner()
        test_res = runner.run_skill_tests(candidate.code, candidate.tests)
        self.assertTrue(test_res.passed, f"Candidate tests failed: {test_res.stderr}")


class TestSkillVectorStore(AsyncTestMixin, unittest.TestCase):
    """Test embedding and semantic description retrieval of skills."""

    def setUp(self) -> None:
        self.vector_store = SkillVectorStore(qdrant_url=None)  # Uses local in-memory fallback

    def test_index_and_search_by_description(self) -> None:
        v1 = SkillVersion(
            version=1,
            code="def execute(inputs): return {'variance': 1.25}",
            tests="import unittest\nclass T(unittest.TestCase):\n def test_1(self): pass",
            input_schema={"type": "object", "properties": {"series": {"type": "array"}}},
            output_schema={"type": "object", "properties": {"variance": {"type": "number"}}},
        )
        skill = Skill(
            id="skill-variance-1",
            name="calculate_sample_variance",
            description="Computes unbiased sample variance for numerical sequences and time series.",
            active_version=1,
            versions={1: v1},
            tags=["statistics", "math"],
        )

        record_id = self.run_async(self.vector_store.index_skill(skill))
        self.assertEqual(record_id, skill.id)

        # Search with semantically related natural language query
        matches = self.run_async(
            self.vector_store.search_by_description(
                query="compute statistics and variance for numerical time series data",
                k=2,
            )
        )
        self.assertGreaterEqual(len(matches), 1)
        top = matches[0]
        self.assertEqual(top["name"], "calculate_sample_variance")
        self.assertEqual(top["active_version"], 1)


class TestSkillLibrary(AsyncTestMixin, unittest.TestCase):
    """Test SkillLibrary: versioning, pre-save testing, semantic retrieval, and automatic rollback."""

    def setUp(self) -> None:
        self.vector_store = SkillVectorStore(qdrant_url=None)
        self.library = SkillLibrary(
            vector_store=self.vector_store,
            rollback_threshold=0.70,
            min_eval_invocations=3,
        )

    def test_save_skill_with_passing_sandbox_tests(self) -> None:
        candidate = ExtractedSkillCandidate(
            name="calculate_fibonacci",
            description="Calculates the n-th Fibonacci number.",
            input_schema={"type": "object", "properties": {"n": {"type": "integer"}}},
            output_schema={"type": "object", "properties": {"result": {"type": "integer"}}},
            code="""
def execute(inputs: dict) -> dict:
    n = inputs.get("n", 0)
    if n <= 0: return {"result": 0}
    if n == 1: return {"result": 1}
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return {"result": b}
""",
            tests="""
import unittest
class FibTest(unittest.TestCase):
    def test_fib_5(self):
        res = execute({"n": 5})
        self.assertEqual(res["result"], 5)
    def test_fib_0(self):
        res = execute({"n": 0})
        self.assertEqual(res["result"], 0)
""",
            tags=["math", "algorithms"],
        )

        skill = self.run_async(self.library.save_candidate(candidate))
        self.assertEqual(skill.name, "calculate_fibonacci")
        self.assertEqual(skill.active_version, 1)
        self.assertEqual(skill.current.status, "active")

        # Verify semantic retrieval by description
        retrieved = self.run_async(self.library.retrieve("compute fibonacci sequence number"))
        self.assertGreaterEqual(len(retrieved), 1)
        self.assertEqual(retrieved[0]["name"], "calculate_fibonacci")

    def test_pre_save_test_failure_rejects_saving(self) -> None:
        broken_candidate = ExtractedSkillCandidate(
            name="broken_skill",
            description="Skill with failing unit tests",
            input_schema={},
            output_schema={},
            code="def execute(inputs): return {'broken': True}",
            tests="""
import unittest
class FailTest(unittest.TestCase):
    def test_failure(self):
        self.assertEqual(1, 2)  # Fails!
""",
        )

        with self.assertRaises(SkillValidationError) as ctx:
            self.run_async(self.library.save_candidate(broken_candidate))

        self.assertIn("Pre-save sandbox tests failed", str(ctx.exception))
        self.assertIsNone(self.library.get_skill("broken_skill"))

    def test_version_upgrade_and_failed_upgrade_rejection(self) -> None:
        # 1. Create stable version 1
        c1 = ExtractedSkillCandidate(
            name="math_multiply",
            description="Multiplies two numbers",
            input_schema={"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}},
            output_schema={"type": "object", "properties": {"product": {"type": "number"}}},
            code="def execute(inputs): return {'product': inputs['a'] * inputs['b']}",
            tests="""
import unittest
class T(unittest.TestCase):
    def test_mult(self): self.assertEqual(execute({'a': 3, 'b': 4})['product'], 12)
""",
        )
        skill = self.run_async(self.library.save_candidate(c1))
        self.assertEqual(skill.active_version, 1)

        # 2. Try upgrading to version 2 with FAILING tests -> must be rejected, v1 stays active
        broken_c2 = ExtractedSkillCandidate(
            name="math_multiply",
            description="Multiplies two numbers with a bug",
            input_schema=c1.input_schema,
            output_schema=c1.output_schema,
            code="def execute(inputs): return {'product': 0}",  # buggy
            tests="""
import unittest
class T(unittest.TestCase):
    def test_mult(self): self.assertEqual(execute({'a': 3, 'b': 4})['product'], 12)
""",
        )
        with self.assertRaises(SkillValidationError):
            self.run_async(self.library.save_candidate(broken_c2))

        # v1 remains active!
        skill_after_failed_upgrade = self.library.get_skill("math_multiply")
        self.assertIsNotNone(skill_after_failed_upgrade)
        self.assertEqual(skill_after_failed_upgrade.active_version, 1)
        self.assertEqual(skill_after_failed_upgrade.current.version, 1)
        self.assertEqual(skill_after_failed_upgrade.versions[2].status, "rejected")

        # 3. Upgrade to version 2 with PASSING tests -> succeeds!
        valid_c2 = ExtractedSkillCandidate(
            name="math_multiply",
            description="Optimized multiplication with float rounding",
            input_schema=c1.input_schema,
            output_schema=c1.output_schema,
            code="def execute(inputs): return {'product': round(inputs['a'] * inputs['b'], 4)}",
            tests="""
import unittest
class T(unittest.TestCase):
    def test_mult(self): self.assertEqual(execute({'a': 3, 'b': 4})['product'], 12)
""",
        )
        upgraded_skill = self.run_async(self.library.save_candidate(valid_c2))
        self.assertEqual(upgraded_skill.active_version, 3)  # version 3 since version 2 was rejected
        self.assertEqual(upgraded_skill.current.status, "active")

    def test_automatic_rollback_on_success_rate_drop(self) -> None:
        # Create v1
        v1_code = """
def execute(inputs: dict) -> dict:
    val = inputs.get("val", 0)
    return {"res": val + 1}
"""
        v1_tests = """
import unittest
class T(unittest.TestCase):
    def test_add(self): self.assertEqual(execute({"val": 5})["res"], 6)
"""
        skill = self.run_async(
            self.library.save_candidate(
                ExtractedSkillCandidate(
                    name="increment_number",
                    description="Increments number by one",
                    input_schema={},
                    output_schema={},
                    code=v1_code,
                    tests=v1_tests,
                )
            )
        )
        self.assertEqual(skill.active_version, 1)

        # Upgrade to v2 (passes basic unit tests, but fails on certain runtime inputs)
        v2_code = """
def execute(inputs: dict) -> dict:
    val = inputs.get("val", 0)
    if val < 0:
        raise ValueError("Negative numbers not supported in v2")
    return {"res": val + 1}
"""
        v2_tests = """
import unittest
class T(unittest.TestCase):
    def test_add(self): self.assertEqual(execute({"val": 5})["res"], 6)
"""
        skill_v2 = self.run_async(self.library.add_version("increment_number", v2_code, v2_tests))
        self.assertEqual(skill_v2.active_version, 2)

        # Simulate 1 success and 2 failures in production (min_eval_invocations=3 -> 1/3 = 0.33 < 0.70 triggers rollback!)
        res1 = self.run_async(self.library.execute("increment_number", {"val": 10}))
        self.assertTrue(res1.success)
        self.assertFalse(res1.rolled_back)

        res2 = self.run_async(self.library.execute("increment_number", {"val": -1}))
        self.assertFalse(res2.success)
        self.assertFalse(res2.rolled_back)

        # 3rd run: success rate is now 1/3 = 0.33 (below 0.70 threshold after >= 3 runs) -> triggers rollback!
        res3 = self.run_async(self.library.execute("increment_number", {"val": -2}))
        self.assertFalse(res3.success)
        self.assertTrue(res3.rolled_back, "Should trigger automatic rollback")
        self.assertIsNotNone(res3.rollback_reason)

        # Verify active version rolled back to version 1!
        rolled_back_skill = self.library.get_skill("increment_number")
        self.assertEqual(rolled_back_skill.active_version, 1)
        self.assertEqual(rolled_back_skill.versions[2].status, "rolled_back")
        self.assertEqual(rolled_back_skill.versions[1].status, "active")
        self.assertGreaterEqual(len(rolled_back_skill.rollback_history), 1)
        self.assertEqual(rolled_back_skill.rollback_history[0].trigger, "success_rate_drop")

        # Subsequent execution now uses restored version 1 (which supports negatives)
        res4 = self.run_async(self.library.execute("increment_number", {"val": -10}))
        self.assertTrue(res4.success)
        self.assertEqual(res4.version_used, 1)
        self.assertEqual(res4.output, {"res": -9})

    def test_manual_rollback(self) -> None:
        c1 = ExtractedSkillCandidate(
            name="text_reverser",
            description="Reverses text",
            input_schema={},
            output_schema={},
            code="def execute(inputs): return {'reversed': inputs['text'][::-1]}",
            tests="import unittest\nclass T(unittest.TestCase):\n def test_1(self): self.assertEqual(execute({'text':'abc'})['reversed'], 'cba')",
        )
        self.run_async(self.library.save_candidate(c1))

        # Upgrade to v2
        c2_code = "def execute(inputs): return {'reversed': ''.join(reversed(inputs['text']))}"
        c2_tests = "import unittest\nclass T(unittest.TestCase):\n def test_1(self): self.assertEqual(execute({'text':'xyz'})['reversed'], 'zyx')"
        self.run_async(self.library.add_version("text_reverser", c2_code, c2_tests))
        self.assertEqual(self.library.get_skill("text_reverser").active_version, 2)

        # Manually rollback to v1
        rolled = self.run_async(self.library.rollback("text_reverser", target_version=1, reason="Operator request"))
        self.assertEqual(rolled.active_version, 1)
        self.assertEqual(rolled.rollback_history[-1].trigger, "manual")


class TestSkillRegistryAndAgentLoopIntegration(AsyncTestMixin, unittest.TestCase):
    """Test LearnedSkill adapter in SkillRegistry and post-task extraction in AgentLoop."""

    def test_learned_skill_registry_execution(self) -> None:
        library = SkillLibrary(vector_store=SkillVectorStore(qdrant_url=None))
        candidate = ExtractedSkillCandidate(
            name="square_root",
            description="Calculates square root",
            input_schema={"type": "object", "properties": {"val": {"type": "number"}}},
            output_schema={"type": "object", "properties": {"sqrt": {"type": "number"}}},
            code="import math\ndef execute(inputs): return {'sqrt': math.sqrt(inputs['val'])}",
            tests="import unittest\nclass T(unittest.TestCase):\n def test_1(self): self.assertEqual(execute({'val': 16})['sqrt'], 4.0)",
        )
        skill = self.run_async(library.save_candidate(candidate))

        registry = SkillRegistry(library=library)
        learned_skill = registry.get("square_root")
        self.assertIsNotNone(learned_skill)
        self.assertEqual(learned_skill.definition.name, "square_root")
        self.assertTrue(learned_skill.definition.is_learned)

        # Execute through BaseSkill interface
        res = self.run_async(learned_skill.execute(val=25.0))
        self.assertEqual(res, {"sqrt": 5.0})

    def test_agent_loop_extracts_skill_after_code_task(self) -> None:
        library = SkillLibrary(vector_store=SkillVectorStore(qdrant_url=None))
        memory = MemoryManager()
        tools = ToolRegistry()

        # Scripted provider:
        # Step 1: Run code in sandbox to compute factorial
        # Step 2: Conclude with final answer
        scripted_responses = [
            LLMResponse(
                thought="Compute factorial using python in sandbox",
                tool_calls=[
                    ToolCall(
                        name="run_python_in_sandbox",
                        arguments={
                            "code": "def factorial(n: int) -> int:\n    return 1 if n <= 1 else n * factorial(n - 1)\nprint(factorial(5))"
                        },
                    )
                ],
            ),
            LLMResponse(
                thought="Task complete",
                content="The factorial of 5 is 120.",
                tool_calls=[],
            ),
        ]
        provider = MockLLMProvider(scripted_responses=scripted_responses)

        loop = AgentLoop(
            provider=provider,
            memory=memory,
            tools=tools,
            skill_library=library,
            max_iterations=5,
        )

        state: AgentLoopState = self.run_async(
            loop.run(goal="Write a function to compute factorial of a number")
        )

        self.assertEqual(state.status, "completed")
        self.assertIsNotNone(state.extracted_skill, "AgentLoop should extract working code into a reusable skill")
        self.assertIn("factorial", state.extracted_skill.name)
        self.assertEqual(state.extracted_skill.active_version, 1)

        # Verify the newly extracted skill is in the library and searchable
        saved_skill = library.get_skill(state.extracted_skill.name)
        self.assertIsNotNone(saved_skill)

        # Subsequent search by description finds it
        matches = self.run_async(library.retrieve("calculate factorial of integer"))
        self.assertGreaterEqual(len(matches), 1)


if __name__ == "__main__":
    unittest.main()
