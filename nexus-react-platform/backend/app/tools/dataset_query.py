"""Dataset query and tabular analysis tool."""

from __future__ import annotations
from typing import Any
from backend.app.tools.base import BaseTool, ToolPermissionScope


# In-memory storage for demo and attached datasets
DATASET_STORE: dict[str, list[dict[str, Any]]] = {
    "quarterly_sales_2026": [
        {"quarter": "Q1", "region": "North America", "revenue": 14200000, "profit_margin": 0.28, "units_sold": 45000},
        {"quarter": "Q1", "region": "Europe", "revenue": 9800000, "profit_margin": 0.24, "units_sold": 31000},
        {"quarter": "Q1", "region": "Asia-Pacific", "revenue": 16500000, "profit_margin": 0.31, "units_sold": 58000},
        {"quarter": "Q2", "region": "North America", "revenue": 15800000, "profit_margin": 0.29, "units_sold": 49000},
        {"quarter": "Q2", "region": "Europe", "revenue": 10500000, "profit_margin": 0.25, "units_sold": 33000},
        {"quarter": "Q2", "region": "Asia-Pacific", "revenue": 18200000, "profit_margin": 0.33, "units_sold": 64000},
        {"quarter": "Q3", "region": "North America", "revenue": 16900000, "profit_margin": 0.30, "units_sold": 52000},
        {"quarter": "Q3", "region": "Europe", "revenue": 11200000, "profit_margin": 0.26, "units_sold": 35000},
        {"quarter": "Q3", "region": "Asia-Pacific", "revenue": 20400000, "profit_margin": 0.35, "units_sold": 71000},
        {"quarter": "Q4", "region": "North America", "revenue": 19500000, "profit_margin": 0.32, "units_sold": 61000},
        {"quarter": "Q4", "region": "Europe", "revenue": 12800000, "profit_margin": 0.27, "units_sold": 39000},
        {"quarter": "Q4", "region": "Asia-Pacific", "revenue": 23600000, "profit_margin": 0.36, "units_sold": 82000},
    ],
    "city_demographics_benchmark": [
        {"city": "Metropolis Alpha", "year": 2024, "population": 4200000, "gdp_billions": 280.5, "growth_rate": 0.021},
        {"city": "Metropolis Alpha", "year": 2026, "population": 4380000, "gdp_billions": 312.0, "growth_rate": 0.023},
        {"city": "Cyberia Prime", "year": 2024, "population": 2900000, "gdp_billions": 195.2, "growth_rate": 0.045},
        {"city": "Cyberia Prime", "year": 2026, "population": 3170000, "gdp_billions": 231.8, "growth_rate": 0.048},
        {"city": "Neo Kyoto", "year": 2024, "population": 5100000, "gdp_billions": 410.0, "growth_rate": 0.012},
        {"city": "Neo Kyoto", "year": 2026, "population": 5220000, "gdp_billions": 435.5, "growth_rate": 0.011},
    ],
    "ai_agent_eval_trajectories": [
        {"run_id": "r-101", "task_type": "math", "model": "gemini-3.8-flash", "iterations": 3, "score": 0.98, "status": "COMPLETED"},
        {"run_id": "r-102", "task_type": "research", "model": "gemini-3.8-flash", "iterations": 5, "score": 0.92, "status": "COMPLETED"},
        {"run_id": "r-103", "task_type": "coding", "model": "gemini-3.8-flash", "iterations": 4, "score": 0.89, "status": "COMPLETED"},
        {"run_id": "r-104", "task_type": "data", "model": "gemini-3.8-flash", "iterations": 4, "score": 0.96, "status": "COMPLETED"},
    ]
}


class DatasetQueryTool(BaseTool):
    """Executes filtering, projection, and aggregations across registered datasets."""

    name = "dataset_query"
    description = (
        "Query registered datasets. Filter by fields, select specific columns, "
        "and compute aggregate statistics (sum, avg, count, min, max)."
    )
    scope = ToolPermissionScope.DATASET_READ
    is_sandboxed = True

    parameters_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {
                "type": "string",
                "description": f"Dataset identifier. Available: {list(DATASET_STORE.keys())}"
            },
            "filters": {
                "type": "object",
                "description": "Key-value equality filters, e.g. {'quarter': 'Q4', 'region': 'North America'}"
            },
            "columns": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of columns to return (omit for all columns)"
            },
            "aggregate": {
                "type": "object",
                "description": "Optional aggregation specification, e.g. {'field': 'revenue', 'func': 'sum' (or 'avg', 'count', 'max', 'min')}"
            },
            "limit": {
                "type": "integer",
                "default": 50,
                "description": "Maximum number of rows to return"
            }
        },
        "required": ["dataset_id"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        dataset_id = str(arguments.get("dataset_id", "")).strip()
        if dataset_id not in DATASET_STORE:
            return {
                "error": f"Dataset '{dataset_id}' not found.",
                "available_datasets": list(DATASET_STORE.keys())
            }

        rows = DATASET_STORE[dataset_id]
        filters = arguments.get("filters", {}) or {}
        columns = arguments.get("columns", None)
        agg = arguments.get("aggregate", None)
        limit = min(int(arguments.get("limit", 50)), 200)

        # Apply filtering
        filtered: list[dict[str, Any]] = []
        for r in rows:
            matches = True
            for k, v in filters.items():
                if k not in r or str(r[k]).lower() != str(v).lower():
                    matches = False
                    break
            if matches:
                filtered.append(r)

        # If aggregation requested
        if agg and isinstance(agg, dict):
            field_name = agg.get("field")
            func = str(agg.get("func", "sum")).lower()
            if not field_name:
                return {"error": "Aggregation missing 'field' parameter."}
            
            vals = [float(r[field_name]) for r in filtered if field_name in r and isinstance(r[field_name], (int, float))]
            if not vals:
                return {"aggregation_result": None, "count": len(filtered), "message": "No numeric values found"}

            if func == "sum":
                agg_res = sum(vals)
            elif func in ("avg", "mean"):
                agg_res = sum(vals) / len(vals)
            elif func == "max":
                agg_res = max(vals)
            elif func == "min":
                agg_res = min(vals)
            elif func == "count":
                agg_res = len(vals)
            else:
                return {"error": f"Unsupported aggregation function '{func}'."}

            return {
                "dataset_id": dataset_id,
                "matched_rows_count": len(filtered),
                "aggregation": {
                    "field": field_name,
                    "function": func,
                    "value": round(agg_res, 4) if isinstance(agg_res, float) else agg_res
                }
            }

        # Project columns
        output_rows: list[dict[str, Any]] = []
        for r in filtered[:limit]:
            if columns and isinstance(columns, list):
                output_rows.append({col: r.get(col) for col in columns if col in r})
            else:
                output_rows.append(r)

        return {
            "dataset_id": dataset_id,
            "total_matched": len(filtered),
            "returned_rows": len(output_rows),
            "rows": output_rows
        }
