from dataclasses import dataclass, field

from domain.interfaces.llm_provider import ILLMProvider
from domain.interfaces.reranker_provider import RerankedItem
from domain.schemas.generation_schema import GroundedClaim, GroundedGenerationResult


@dataclass
class VerificationReport:
    verified_claims: list[GroundedClaim] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    citation_statuses: dict[int, str] = field(default_factory=dict)  # citation_id -> entailed/neutral/contradicted
    pass_rate: float = 0.0


class EntailmentVerifier:
    """Post-generation citation verifier checking claim entailment against cited chunks."""

    SYSTEM_PROMPT = (
        "ENTAILMENT_CHECK: Given PREMISE (source chunks) and HYPOTHESIS (a claim), "
        "reply with ONLY one word: ENTAILED, NEUTRAL, or CONTRADICTED."
    )

    def __init__(self, llm: ILLMProvider) -> None:
        self.llm = llm

    async def verify(
        self,
        generation: GroundedGenerationResult,
        context_items: list[RerankedItem],
    ) -> VerificationReport:
        if not generation.claims:
            return VerificationReport(
                verified_claims=[],
                unsupported_claims=list(generation.unsupported_claims),
                citation_statuses={},
                pass_rate=0.0,
            )

        chunk_map = {idx: item.content for idx, item in enumerate(context_items, start=1)}
        verified: list[GroundedClaim] = []
        unsupported: list[str] = list(generation.unsupported_claims)
        statuses: dict[int, str] = {}

        for claim in generation.claims:
            valid_ids = [cid for cid in claim.citation_ids if cid in chunk_map]
            if not valid_ids:
                unsupported.append(claim.text)
                continue

            premise = "\n".join(chunk_map[cid] for cid in valid_ids)
            resp = await self.llm.generate(
                system_prompt=self.SYSTEM_PROMPT,
                user_prompt=f"PREMISE: {premise}\nHYPOTHESIS: {claim.text}",
                temperature=0.0,
                max_tokens=16,
            )
            verdict = resp.content.strip().upper()
            if "ENTAILED" in verdict:
                verified.append(GroundedClaim(text=claim.text, citation_ids=valid_ids))
                for cid in valid_ids:
                    statuses[cid] = "entailed"
            elif "CONTRADICT" in verdict:
                unsupported.append(claim.text)
                for cid in valid_ids:
                    statuses[cid] = "contradicted"
            else:
                unsupported.append(claim.text)
                for cid in valid_ids:
                    statuses.setdefault(cid, "neutral")

        total = len(generation.claims)
        pass_rate = len(verified) / total if total > 0 else 0.0
        return VerificationReport(
            verified_claims=verified,
            unsupported_claims=unsupported,
            citation_statuses=statuses,
            pass_rate=round(pass_rate, 4),
        )
