"""Integration tests for FastAPI REST endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient
from backend.app.main import app


@pytest.mark.asyncio
async def test_health_check_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "online"
        assert "NEXUS-ReAct" in data["service"]


@pytest.mark.asyncio
async def test_auth_login_and_me():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Login
        login_res = await client.post("/api/v1/auth/login", json={
            "email": "admin@nexus-react.io",
            "password": "admin1234"
        })
        assert login_res.status_code == 200
        token_data = login_res.json()
        assert "access_token" in token_data
        token = token_data["access_token"]

        # Call /me with token
        me_res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        me_data = me_res.json()
        assert me_data["email"] == "admin@nexus-react.io"
        assert me_data["role"] == "admin"


@pytest.mark.asyncio
async def test_tools_list_and_execute():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # List tools
        res = await client.get("/api/v1/tools/")
        assert res.status_code == 200
        tools = res.json()
        assert len(tools) >= 5
        tool_names = [t["name"] for t in tools]
        assert "math_calculator" in tool_names
        assert "python_code_runner" in tool_names

        # Execute calculator tool
        calc_res = await client.post("/api/v1/tools/math_calculator/execute", json={
            "arguments": {"expression": "25 * 4 + 50"}
        })
        assert calc_res.status_code == 200
        cdata = calc_res.json()
        assert cdata["success"] is True
        assert cdata["output"]["result"] == 150


@pytest.mark.asyncio
async def test_datasets_endpoints():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # List datasets
        res = await client.get("/api/v1/datasets/")
        assert res.status_code == 200
        datasets = res.json()
        assert len(datasets) >= 2

        # Preview dataset
        prev_res = await client.get("/api/v1/datasets/quarterly_sales_2026?limit=5")
        assert prev_res.status_code == 200
        pdata = prev_res.json()
        assert pdata["dataset_id"] == "quarterly_sales_2026"
        assert len(pdata["rows"]) <= 5


@pytest.mark.asyncio
async def test_agent_runs_lifecycle():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Trigger run
        run_res = await client.post("/api/v1/agent/run", json={
            "task_id": "api-test-run-101",
            "goal": "Analyze quarterly sales and compute total revenue for Q4.",
            "config": {"max_iterations": 5}
        })
        assert run_res.status_code == 200
        rdata = run_res.json()
        assert rdata["task_id"] == "api-test-run-101"

        # List runs
        runs_res = await client.get("/api/v1/agent/runs")
        assert runs_res.status_code == 200
        runs_list = runs_res.json()
        assert len(runs_list) >= 1


@pytest.mark.asyncio
async def test_metrics_prometheus_exposition():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/v1/observability/metrics")
        assert res.status_code == 200
        assert "nexus_agent_runs_total" in res.text
        assert "nexus_agent_active_runs" in res.text
