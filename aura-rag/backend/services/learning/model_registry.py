from dataclasses import dataclass


@dataclass
class ModelVersion:
    version: str
    model_name: str
    ndcg_at_10: float
    faithfulness: float
    is_active: bool = False
    notes: str = ""


class ModelRegistry:
    """Model registry with semantic versioning, shadow-mode evaluation gate, and rollback."""

    def __init__(self) -> None:
        self._versions: list[ModelVersion] = [
            ModelVersion(
                version="v1.0.0",
                model_name="BAAI/bge-reranker-large",
                ndcg_at_10=0.81,
                faithfulness=0.90,
                is_active=True,
                notes="Initial production baseline",
            )
        ]

    def list_versions(self) -> list[ModelVersion]:
        return list(self._versions)

    def get_active(self) -> ModelVersion:
        for v in self._versions:
            if v.is_active:
                return v
        return self._versions[-1]

    def register_and_evaluate_shadow(
        self,
        version: str,
        model_name: str,
        ndcg_at_10: float,
        faithfulness: float,
    ) -> tuple[bool, ModelVersion]:
        """Promote only if nDCG@10 improves by >= 3% and faithfulness does not degrade."""
        current = self.get_active()
        ndcg_gain = (ndcg_at_10 - current.ndcg_at_10) / max(1e-6, current.ndcg_at_10)
        should_promote = ndcg_gain >= 0.03 and faithfulness >= current.faithfulness

        candidate = ModelVersion(
            version=version,
            model_name=model_name,
            ndcg_at_10=ndcg_at_10,
            faithfulness=faithfulness,
            is_active=should_promote,
            notes="Promoted via shadow gate" if should_promote else "Rejected: insufficient gain",
        )
        if should_promote:
            for v in self._versions:
                v.is_active = False
        self._versions.append(candidate)
        return should_promote, candidate

    def rollback(self, target_version: str) -> ModelVersion | None:
        found = next((v for v in self._versions if v.version == target_version), None)
        if not found:
            return None
        for v in self._versions:
            v.is_active = v.version == target_version
        return found
