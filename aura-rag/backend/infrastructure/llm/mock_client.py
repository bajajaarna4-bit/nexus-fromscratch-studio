import json
import re

from domain.interfaces.llm_provider import ILLMProvider, LLMResponse


class MockLLMProvider(ILLMProvider):
    """Deterministic grounded LLM for offline dev, demos, and CI tests."""

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 1500,
    ) -> LLMResponse:
        # Handle query rewriting / expansion prompts
        if "ALTERNATIVE_QUERIES" in system_prompt or "query variations" in system_prompt.lower():
            q = user_prompt.strip().splitlines()[-1]
            return LLMResponse(
                content=json.dumps([q, f"{q} details", f"{q} policy overview"]),
                model="mock-aura-1",
            )

        # Handle entailment verification prompts
        if "ENTAILMENT_CHECK" in system_prompt:
            premise_match = re.search(r"PREMISE:\s*(.+?)\nHYPOTHESIS:", user_prompt, re.DOTALL)
            hyp_match = re.search(r"HYPOTHESIS:\s*(.+)$", user_prompt, re.DOTALL)
            premise = (premise_match.group(1) if premise_match else "").lower()
            hyp = (hyp_match.group(1) if hyp_match else "").lower()
            hyp_terms = set(re.findall(r"[a-z0-9]{3,}", hyp))
            prem_terms = set(re.findall(r"[a-z0-9]{3,}", premise))
            overlap = len(hyp_terms & prem_terms) / max(1, len(hyp_terms))
            verdict = "ENTAILED" if overlap >= 0.35 else "NEUTRAL"
            return LLMResponse(content=verdict, model="mock-aura-1")

        # Handle grounded generation prompt: extract [1], [2]... chunks
        chunk_matches = re.findall(r"\[(\d+)\]\s*(.+?)(?=\n\[\d+\]|\n\nQUESTION:|$)", user_prompt, re.DOTALL)
        question_match = re.search(r"QUESTION:\s*(.+)$", user_prompt, re.DOTALL)
        question = question_match.group(1).strip() if question_match else user_prompt.strip()
        q_terms = set(re.findall(r"[a-z0-9]{3,}", question.lower()))

        if not chunk_matches:
            payload = {
                "answer": "I could not find relevant information in the provided context.",
                "claims": [],
                "llm_confidence": 0.15,
                "unsupported_claims": [],
            }
            return LLMResponse(content=json.dumps(payload), model="mock-aura-1")

        scored_chunks: list[tuple[int, str, float]] = []
        for idx_str, body in chunk_matches:
            clean_body = " ".join(body.strip().split())
            b_terms = set(re.findall(r"[a-z0-9]{3,}", clean_body.lower()))
            overlap = len(q_terms & b_terms) / max(1, len(q_terms))
            scored_chunks.append((int(idx_str), clean_body, overlap))

        scored_chunks.sort(key=lambda x: x[2], reverse=True)
        top_chunks = [c for c in scored_chunks[:2] if c[2] > 0.0]

        if not top_chunks:
            payload = {
                "answer": "The retrieved context does not contain sufficient evidence to answer this question.",
                "claims": [],
                "llm_confidence": 0.2,
                "unsupported_claims": [],
            }
            return LLMResponse(content=json.dumps(payload), model="mock-aura-1")

        claims = []
        answer_parts = []
        for cid, body, _ in top_chunks:
            first_sent = body.split(".")[0].strip()
            if not first_sent.endswith("."):
                first_sent += "."
            claims.append({"text": first_sent, "citation_ids": [cid]})
            answer_parts.append(f"{first_sent} [{cid}]")

        avg_overlap = sum(c[2] for c in top_chunks) / len(top_chunks)
        confidence = min(0.95, max(0.45, 0.55 + avg_overlap * 0.45))

        payload = {
            "answer": " ".join(answer_parts),
            "claims": claims,
            "llm_confidence": round(confidence, 3),
            "unsupported_claims": [],
        }
        return LLMResponse(
            content=json.dumps(payload),
            model="mock-aura-1",
            prompt_tokens=len(user_prompt) // 4,
            completion_tokens=len(json.dumps(payload)) // 4,
        )
