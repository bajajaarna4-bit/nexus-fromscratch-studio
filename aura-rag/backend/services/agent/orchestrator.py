import time

from domain.interfaces.embedding_provider import IEmbeddingProvider
from domain.interfaces.llm_provider import ILLMProvider
from domain.interfaces.reranker_provider import IRerankerProvider, RerankedItem
from domain.interfaces.search_provider import ISearchProvider
from domain.interfaces.vector_store import IVectorStore
from domain.schemas.generation_schema import AgentTraceStep, CitationDetail, GroundedClaim
from services.confidence.scorer import ConfidenceResult, ConfidenceScorer
from services.fallback.web_search_service import WebSearchFallbackService
from services.generation.cited_generator import CitedGenerator
from services.retrieval.hybrid_retriever import HybridRetriever
from services.retrieval.query_rewriter import QueryRewriter
from services.retrieval.reranker import RerankAndPackService
from services.verification.entailment_verifier import EntailmentVerifier


class AgentOrchestratorResult:
    def __init__(
        self,
        answer: str,
        claims: list[GroundedClaim],
        citations: list[CitationDetail],
        confidence: ConfidenceResult,
        used_web_fallback: bool,
        suggested_followups: list[str],
        trace: list[AgentTraceStep],
    ) -> None:
        self.answer = answer
        self.claims = claims
        self.citations = citations
        self.confidence = confidence
        self.used_web_fallback = used_web_fallback
        self.suggested_followups = suggested_followups
        self.trace = trace


class AgentOrchestrator:
    """State-machine orchestrator:
    route -> rewrite -> retrieve -> rerank -> generate -> verify -> score -> (web_fallback) -> finalize
    """

    def __init__(
        self,
        vector_store: IVectorStore,
        embedder: IEmbeddingProvider,
        reranker: IRerankerProvider,
        llm: ILLMProvider,
        search_provider: ISearchProvider,
        high_threshold: float = 0.75,
        medium_threshold: float = 0.50,
    ) -> None:
        self.rewriter = QueryRewriter(llm)
        self.retriever = HybridRetriever(vector_store, embedder)
        self.packer = RerankAndPackService(reranker)
        self.generator = CitedGenerator(llm)
        self.verifier = EntailmentVerifier(llm)
        self.scorer = ConfidenceScorer(high_threshold, medium_threshold)
        self.web_fallback = WebSearchFallbackService(search_provider, reranker)

    async def run(
        self,
        workspace_id: str,
        query: str,
        top_k: int = 6,
        enable_web_fallback: bool = True,
        force_web_search: bool = False,
        filters: dict | None = None,
    ) -> AgentOrchestratorResult:
        trace: list[AgentTraceStep] = []

        # 1. Route & Rewrite
        t0 = time.perf_counter()
        expanded_queries = await self.rewriter.expand_query(query)
        trace.append(
            AgentTraceStep(
                step="rewrite",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Expanded into {len(expanded_queries)} query variants",
            )
        )

        # 2. Hybrid Retrieval
        t0 = time.perf_counter()
        retrieved = await self.retriever.retrieve(
            workspace_id=workspace_id,
            queries=expanded_queries,
            top_k=max(15, top_k * 3),
            filters=filters,
        )
        trace.append(
            AgentTraceStep(
                step="retrieve",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Hybrid dense+BM25 retrieved {len(retrieved)} candidates",
            )
        )

        # 3. Rerank & MMR Pack
        t0 = time.perf_counter()
        packed = await self.packer.rerank_and_select(query, retrieved, top_k=top_k)
        trace.append(
            AgentTraceStep(
                step="rerank",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Reranked and packed {len(packed)} diverse chunks",
            )
        )

        # 4. Grounded Generation + Verification + Confidence
        used_web = False
        if force_web_search and enable_web_fallback:
            packed, used_web = await self._run_web_fallback(query, top_k, trace)

        t0 = time.perf_counter()
        gen_result = await self.generator.generate_cited(query, packed)
        trace.append(
            AgentTraceStep(
                step="generate",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Generated {len(gen_result.claims)} cited claims",
            )
        )

        t0 = time.perf_counter()
        verification = await self.verifier.verify(gen_result, packed)
        confidence = self.scorer.score(query, packed, verification, gen_result.llm_confidence)
        trace.append(
            AgentTraceStep(
                step="verify",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Pass rate {verification.pass_rate:.0%}, confidence {confidence.score:.2f} ({confidence.tier})",
            )
        )

        # 5. Automatic Web Fallback if LOW confidence
        if confidence.tier == "LOW" and enable_web_fallback and not used_web:
            web_packed, used_web = await self._run_web_fallback(query, top_k, trace)
            if web_packed:
                packed = web_packed
                gen_result = await self.generator.generate_cited(query, packed)
                verification = await self.verifier.verify(gen_result, packed)
                confidence = self.scorer.score(query, packed, verification, gen_result.llm_confidence)

        # 6. Finalize Citations or Honest Refusal
        citations = self._build_citations(packed, verification.citation_statuses)
        followups: list[str] = []
        final_answer = gen_result.answer
        if confidence.tier == "LOW" and not verification.verified_claims:
            final_answer = (
                "I couldn't find reliable evidence in the knowledge base or web search to answer this accurately."
            )
            followups = self.web_fallback.build_refusal_followups(query)

        trace.append(AgentTraceStep(step="finalize", detail=f"Completed with tier={confidence.tier}"))
        return AgentOrchestratorResult(
            answer=final_answer,
            claims=verification.verified_claims,
            citations=citations,
            confidence=confidence,
            used_web_fallback=used_web,
            suggested_followups=followups,
            trace=trace,
        )

    async def _run_web_fallback(
        self, query: str, top_k: int, trace: list[AgentTraceStep]
    ) -> tuple[list[RerankedItem], bool]:
        t0 = time.perf_counter()
        web_items = await self.web_fallback.search_and_rerank(query, top_k=min(4, top_k))
        trace.append(
            AgentTraceStep(
                step="fallback",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                detail=f"Web search fallback returned {len(web_items)} sources",
            )
        )
        return web_items, bool(web_items)

    @staticmethod
    def _build_citations(
        packed: list[RerankedItem], statuses: dict[int, str]
    ) -> list[CitationDetail]:
        citations: list[CitationDetail] = []
        for idx, item in enumerate(packed, start=1):
            meta = item.metadata
            status = statuses.get(idx, "neutral")
            citations.append(
                CitationDetail(
                    citation_index=idx,
                    chunk_id=None if meta.get("source_type") == "web" else item.chunk_id,
                    document_id=meta.get("document_id"),
                    doc_title=str(meta.get("doc_title", "Document")),
                    page_number=int(meta.get("page_number", 1)),
                    snippet=item.content[:400],
                    source_type=str(meta.get("source_type", "knowledge_base")),
                    source_url=str(meta.get("source_url", "")),
                    char_start=int(meta.get("char_start", 0)),
                    char_end=int(meta.get("char_end", len(item.content))),
                    relevance_score=round(item.rerank_score, 4),
                    is_verified=status == "entailed",
                    verification_status=status,
                )
            )
        return citations
