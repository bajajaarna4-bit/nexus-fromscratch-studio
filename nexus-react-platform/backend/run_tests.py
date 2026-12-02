"""Standalone runner for verifying engine and tools."""

import asyncio
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.tests.test_agent_engine import (
    test_math_calculator_evaluates_correctly,
    test_sandboxed_python_code_runner_blocks_os_import,
    test_http_fetch_blocks_ssrf,
    test_react_engine_nominal_flow,
    test_react_engine_self_critique_catch,
    test_react_engine_graceful_degradation_ladder,
)
from backend.tests.test_api import (
    test_health_check_endpoint,
    test_auth_login_and_me,
    test_tools_list_and_execute,
    test_datasets_endpoints,
    test_agent_runs_lifecycle,
    test_metrics_prometheus_exposition,
)


async def main():
    print("=== RUNNING ENGINE TESTS ===")

    print("1. Testing Math Calculator...", end=" ")
    await test_math_calculator_evaluates_correctly()
    print("PASS")

    print("2. Testing Sandboxed Code Runner (Security Blockers)...", end=" ")
    await test_sandboxed_python_code_runner_blocks_os_import()
    print("PASS")

    print("3. Testing HTTP Fetch (SSRF Protection)...", end=" ")
    await test_http_fetch_blocks_ssrf()
    print("PASS")

    print("4. Testing ReAct Engine Nominal Flow...", end=" ")
    await test_react_engine_nominal_flow()
    print("PASS")

    print("5. Testing ReAct Engine Self-Critique Rejection & Replan...", end=" ")
    await test_react_engine_self_critique_catch()
    print("PASS")

    print("6. Testing ReAct Engine Graceful Degradation Ladder...", end=" ")
    await test_react_engine_graceful_degradation_ladder()
    print("PASS")

    print("\n=== RUNNING FASTAPI INTEGRATION TESTS ===")

    print("7. Testing Health Check Endpoint...", end=" ")
    await test_health_check_endpoint()
    print("PASS")

    print("8. Testing Auth Login & RBAC /me...", end=" ")
    await test_auth_login_and_me()
    print("PASS")

    print("9. Testing Tools Catalog & Sandboxed Execution...", end=" ")
    await test_tools_list_and_execute()
    print("PASS")

    print("10. Testing Datasets Listing & Preview...", end=" ")
    await test_datasets_endpoints()
    print("PASS")

    print("11. Testing Agent Runs Lifecycle...", end=" ")
    await test_agent_runs_lifecycle()
    print("PASS")

    print("12. Testing Prometheus Metrics Exposition...", end=" ")
    await test_metrics_prometheus_exposition()
    print("PASS")

    print("\nALL 12/12 SYSTEM & INTEGRATION TESTS PASSED PERFECTLY!")


if __name__ == "__main__":
    asyncio.run(main())
