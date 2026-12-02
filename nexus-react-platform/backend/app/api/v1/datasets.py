"""Dataset management, tabular exploration, and agent attachment endpoints."""

from __future__ import annotations
from typing import Annotated, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.app.api.deps import CurrentUser, get_current_user
from backend.app.tools.dataset_query import DATASET_STORE

router = APIRouter(prefix="/datasets", tags=["Datasets & Connectors"])


class ImportDatasetRequest(BaseModel):
    dataset_id: str
    description: str = ""
    source: str = "custom"  # "kaggle", "huggingface", "uci", "custom"
    rows: list[dict[str, Any]]


@router.get("/")
async def list_datasets(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[dict[str, Any]]:
    """List all available datasets in workspace."""
    results = []
    for d_id, rows in DATASET_STORE.items():
        cols = list(rows[0].keys()) if rows else []
        results.append({
            "dataset_id": d_id,
            "row_count": len(rows),
            "columns": cols,
            "sample_row": rows[0] if rows else {},
        })
    return results


@router.get("/{dataset_id}")
async def get_dataset_preview(
    dataset_id: str,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    limit: int = 50,
) -> dict[str, Any]:
    """Preview dataset records and schema."""
    if dataset_id not in DATASET_STORE:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not found.")
    rows = DATASET_STORE[dataset_id]
    cols = list(rows[0].keys()) if rows else []
    return {
        "dataset_id": dataset_id,
        "total_rows": len(rows),
        "columns": cols,
        "rows": rows[:limit],
    }


@router.post("/import")
async def import_dataset(
    payload: ImportDatasetRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Import or attach external datasets (Kaggle, Hugging Face, UCI, open data)."""
    if not payload.rows:
        raise HTTPException(status_code=400, detail="Cannot import empty dataset.")
    DATASET_STORE[payload.dataset_id] = payload.rows
    return {
        "dataset_id": payload.dataset_id,
        "rows_imported": len(payload.rows),
        "status": "ready",
    }
