import json

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_user, verify_workspace_access
from domain.entities.citation import Citation
from domain.entities.conversation import Conversation
from domain.entities.knowledge_gap import KnowledgeGap
from domain.entities.message import Message
from domain.entities.user import User
from domain.entities.workspace import Workspace
from domain.schemas.generation_schema import QueryRequest, QueryResponse
from infrastructure.db.session import get_db
from infrastructure.embeddings.factory import get_embedding_provider
from infrastructure.llm.factory import get_llm_provider
from infrastructure.rerankers.factory import get_reranker_provider
from infrastructure.search.factory import get_search_provider
from infrastructure.vector_stores.factory import get_vector_store
from services.agent.orchestrator import AgentOrchestrator

router = APIRouter(prefix="/workspaces/{workspace_id}/query", tags=["Query & Agent"])


@router.post("", response_model=QueryResponse)
async def query_workspace(
    payload: QueryRequest,
    workspace: Workspace = Depends(verify_workspace_access),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QueryResponse:
    conv_id = payload.conversation_id
    if not conv_id:
        conv = Conversation(
            workspace_id=workspace.id,
            user_id=current_user.id,
            title=payload.query[:80],
        )
        db.add(conv)
        await db.flush()
        conv_id = conv.id

    user_msg = Message(
        conversation_id=conv_id,
        role="user",
        content=payload.query,
    )
    db.add(user_msg)
    await db.flush()

    orchestrator = AgentOrchestrator(
        vector_store=get_vector_store(),
        embedder=get_embedding_provider(),
        reranker=get_reranker_provider(),
        llm=get_llm_provider(),
        search_provider=get_search_provider(),
        high_threshold=workspace.confidence_threshold_high,
        medium_threshold=workspace.confidence_threshold_medium,
    )
    use_fallback = (
        payload.enable_web_fallback
        if payload.enable_web_fallback is not None
        else workspace.enable_web_fallback
    )
    result = await orchestrator.run(
        workspace_id=workspace.id,
        query=payload.query,
        top_k=payload.top_k,
        enable_web_fallback=use_fallback,
        force_web_search=payload.force_web_search,
        filters=payload.filters,
    )

    assistant_msg = Message(
        conversation_id=conv_id,
        role="assistant",
        content=result.answer,
        confidence_score=result.confidence.score,
        confidence_tier=result.confidence.tier,
        status="fallback" if result.used_web_fallback else "completed",
        raw_response_json=json.dumps({"trace": [t.model_dump() for t in result.trace]}),
    )
    db.add(assistant_msg)
    await db.flush()

    for cit in result.citations:
        db.add(
            Citation(
                message_id=assistant_msg.id,
                chunk_id=cit.chunk_id,
                citation_index=cit.citation_index,
                doc_title=cit.doc_title,
                page_number=cit.page_number,
                snippet=cit.snippet,
                source_type=cit.source_type,
                source_url=cit.source_url,
                char_start=cit.char_start,
                char_end=cit.char_end,
                relevance_score=cit.relevance_score,
                is_verified=cit.is_verified,
                verification_status=cit.verification_status,
            )
        )

    if result.confidence.tier == "LOW":
        db.add(
            KnowledgeGap(
                workspace_id=workspace.id,
                query=payload.query,
                reason="low_confidence",
            )
        )

    await db.commit()
    return QueryResponse(
        message_id=assistant_msg.id,
        conversation_id=conv_id,
        answer=result.answer,
        claims=result.claims,
        citations=result.citations,
        confidence_score=result.confidence.score,
        confidence_tier=result.confidence.tier,
        used_web_fallback=result.used_web_fallback,
        suggested_followups=result.suggested_followups,
        trace=result.trace,
    )
