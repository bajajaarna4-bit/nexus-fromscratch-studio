from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentTextIngestRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    file_type: str = Field(default="md", pattern="^(md|txt|html|csv|url)$")
    source_url: str = Field(default="")
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    title: str
    file_type: str
    source_url: str
    content_hash: str
    status: str
    error_message: str
    total_pages: int
    total_chunks: int
    file_size_bytes: int
    created_at: datetime


class ChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    workspace_id: str
    chunk_index: int
    content: str
    char_start: int
    char_end: int
    page_number: int
    section_heading: str
    content_hash: str
    created_at: datetime


class IngestionStatusEvent(BaseModel):
    document_id: str
    status: str
    stage: str
    progress: float = Field(ge=0.0, le=1.0)
    message: str = ""
