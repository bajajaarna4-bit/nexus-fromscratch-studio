"""Source Trust Scoring & Memory Overwrite Protection.
Ensures low-trust web content cannot overwrite or degrade high-trust memories.
"""

import logging
from typing import Dict, Optional, Tuple
from pydantic import BaseModel

from app.safety.audit import AuditLog

logger = logging.getLogger("selflearner.safety.trust")


class TrustEvaluation(BaseModel):
    source: str
    trust_score: float
    tier: str
    allowed_to_overwrite: bool
    reason: str


class SourceTrustPolicy:
    """Evaluates source trustworthiness and guards high-trust memories from low-trust overwrites."""

    DEFAULT_SOURCE_TRUST: Dict[str, float] = {
        "system": 1.0,
        "user": 0.95,
        "verified_skill": 0.95,
        "reflection": 0.90,
        "github": 0.90,
        "pdf": 0.85,
        "text": 0.85,
        "learn_mode": 0.82,
        "agent": 0.80,
        "youtube": 0.70,
        "web": 0.55,
        "web_search": 0.50,
        "unknown": 0.40,
        "untrusted_web": 0.25,
    }

    def __init__(
        self,
        high_trust_threshold: float = 0.75,
        audit_log: Optional[AuditLog] = None,
    ) -> None:
        self.high_trust_threshold = high_trust_threshold
        self.audit_log = audit_log

    def score_source(
        self,
        source: str,
        explicit_score: Optional[float] = None,
    ) -> float:
        """Compute calibrated trust score (0.0 - 1.0) for a memory source."""
        if explicit_score is not None:
            return round(max(0.0, min(1.0, explicit_score)), 4)

        lower = (source or "unknown").lower().strip()
        for prefix, base_score in self.DEFAULT_SOURCE_TRUST.items():
            if lower == prefix or lower.startswith(f"{prefix}:"):
                return base_score

        if lower.startswith("http://") or lower.startswith("https://"):
            if "github.com" in lower or "arxiv.org" in lower or "docs." in lower:
                return 0.85
            return 0.50

        return self.DEFAULT_SOURCE_TRUST["unknown"]

    def can_overwrite(
        self,
        existing_source: str,
        existing_confidence: float,
        new_source: str,
        new_confidence: float,
        existing_trust_score: Optional[float] = None,
        new_trust_score: Optional[float] = None,
        record_id: str = "",
    ) -> TrustEvaluation:
        """Determine whether an incoming memory record may overwrite an existing one.
        
        Rule: If existing memory has high trust (>= high_trust_threshold or higher effective trust),
        a lower-trust source (such as untrusted/low-trust web content) is BLOCKED from overwriting it.
        """
        eff_existing = (
            existing_trust_score
            if existing_trust_score is not None
            else min(1.0, (self.score_source(existing_source) * 0.6) + (existing_confidence * 0.4))
        )
        eff_new = (
            new_trust_score
            if new_trust_score is not None
            else min(1.0, (self.score_source(new_source) * 0.6) + (new_confidence * 0.4))
        )

        # Block overwrite if existing memory is high-trust and incoming source is lower-trust
        if eff_existing >= self.high_trust_threshold and eff_new < eff_existing:
            reason = (
                f"Blocked overwrite of high-trust memory '{record_id}' "
                f"(source='{existing_source}', trust={eff_existing:.2f}) by lower-trust content "
                f"(source='{new_source}', trust={eff_new:.2f})."
            )
            logger.warning(reason)
            if self.audit_log:
                self.audit_log.log(
                    action_type="memory_overwrite_blocked",
                    target=record_id or existing_source,
                    status="blocked",
                    actor=new_source,
                    risk_level="high",
                    details={
                        "existing_source": existing_source,
                        "existing_trust": round(eff_existing, 4),
                        "new_source": new_source,
                        "new_trust": round(eff_new, 4),
                    },
                )
            return TrustEvaluation(
                source=new_source,
                trust_score=round(eff_new, 4),
                tier="low" if eff_new < 0.6 else "medium",
                allowed_to_overwrite=False,
                reason=reason,
            )

        return TrustEvaluation(
            source=new_source,
            trust_score=round(eff_new, 4),
            tier="high" if eff_new >= self.high_trust_threshold else "medium",
            allowed_to_overwrite=True,
            reason="Trust check passed.",
        )
