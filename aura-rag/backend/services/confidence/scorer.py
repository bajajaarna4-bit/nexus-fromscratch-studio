import re
from dataclasses import dataclass

from domain.interfaces.reranker_provider import RerankedItem
from services.verification.entailment_verifier import VerificationReport


@dataclass
class ConfidenceResult:
    score: float
    tier: str  # HIGH, MEDIUM, LOW
    breakdown: dict[str, float]


class ConfidenceScorer:
    """Multi-factor composite confidence calculator:
    C = 0.15*S_retrieval + 0.25*S_rerank + 0.15*C_entity + 0.35*P_citation + 0.10*S_llm
    """

    def __init__(
        self,
        high_threshold: float = 0.75,
        medium_threshold: float = 0.50,
    ) -> None:
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def score(
        self,
        query: str,
        context_items: list[RerankedItem],
        verification: VerificationReport,
        llm_confidence: float,
    ) -> ConfidenceResult:
        if not context_items:
            return ConfidenceResult(
                score=0.1,
                tier="LOW",
                breakdown={
                    "retrieval": 0.0,
                    "rerank": 0.0,
                    "entity_coverage": 0.0,
                    "citation_pass_rate": 0.0,
                    "llm_confidence": llm_confidence,
                },
            )

        top_k = context_items[:3]
        s_retrieval = sum(float(item.metadata.get("dense_score", item.base_score)) for item in top_k) / len(top_k)
        s_rerank = sum(item.rerank_score for item in top_k) / len(top_k)

        q_entities = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
        combined_ctx = " ".join(item.content.lower() for item in top_k)
        ctx_terms = set(re.findall(r"[a-z0-9]{3,}", combined_ctx))
        c_entity = len(q_entities & ctx_terms) / max(1, len(q_entities))

        p_citation = verification.pass_rate
        s_llm = max(0.0, min(1.0, llm_confidence))

        composite = (
            0.15 * min(1.0, s_retrieval)
            + 0.25 * min(1.0, s_rerank)
            + 0.15 * min(1.0, c_entity)
            + 0.35 * min(1.0, p_citation)
            + 0.10 * s_llm
        )
        composite = round(max(0.0, min(1.0, composite)), 4)

        if composite >= self.high_threshold:
            tier = "HIGH"
        elif composite >= self.medium_threshold:
            tier = "MEDIUM"
        else:
            tier = "LOW"

        return ConfidenceResult(
            score=composite,
            tier=tier,
            breakdown={
                "retrieval": round(s_retrieval, 3),
                "rerank": round(s_rerank, 3),
                "entity_coverage": round(c_entity, 3),
                "citation_pass_rate": round(p_citation, 3),
                "llm_confidence": round(s_llm, 3),
            },
        )
