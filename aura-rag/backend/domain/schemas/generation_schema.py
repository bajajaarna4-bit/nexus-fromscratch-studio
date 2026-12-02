from typing import Any

from pydantic import BaseModel, Field


class GroundedClaim(BaseModel):
    text: str = Field(description="Atomic factual sentence or clause")
    citation_ids: list[int] = Field(default_factory=list, description="1-based context chunk IDs")


class GroundedGenerationResult(BaseModel):
    answer: str = Field(description="Synthesized narrative with inline [1] citation chips")
    claims: list[GroundedClaim] = Field(default_factory=list)
    llm_confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    unsupported_claims: list[str] = Field(default_factory=list)


class CitationDetail(BaseModel):
    citation_index: int
    chunk_id: str | None = None
    document_id: str | None = None
    doc_title: str
    page_number: int = 1
    snippet: str
    source_type: str = "knowledge_base"
    source_url: str = ""
    char_start: int = 0
    char_end: int = 0
    relevance_score: float = 0.0
    is_verified: bool = True
    verification_status: str = "entailed"


class AgentTraceStep(BaseModel):
    step: str
    status: str = "completed"
    duration_ms: float = 0.0
    detail: str = ""


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    top_k: int = Field(default=6, ge=1, le=20)
    enable_web_fallback: bool | None = None
    force_web_search: bool = False
    filters: dict[str, Any] = Field(default_factory=dict)


class QueryResponse(BaseModel):
    message_id: str
    conversation_id: str
    answer: str
    claims: list[GroundedClaim]
    citations: list[CitationDetail]
    confidence_score: float
    confidence_tier: str  # HIGH, MEDIUM, LOW
    used_web_fallback: bool = False
    suggested_followups: list[str] = Field(default_factory=list)
    trace: list[AgentTraceStep] = Field(default_factory=list)
    cache_hit: bool = False
