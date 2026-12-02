import math


def recall_at_k(relevant_ids: set[str], retrieved_ids: list[str], k: int = 10) -> float:
    if not relevant_ids:
        return 0.0
    hits = len(relevant_ids & set(retrieved_ids[:k]))
    return round(hits / len(relevant_ids), 4)


def mean_reciprocal_rank(relevant_ids: set[str], retrieved_ids: list[str]) -> float:
    for rank, cid in enumerate(retrieved_ids, start=1):
        if cid in relevant_ids:
            return round(1.0 / rank, 4)
    return 0.0


def ndcg_at_k(relevant_ids: set[str], retrieved_ids: list[str], k: int = 10) -> float:
    if not relevant_ids:
        return 0.0
    dcg = 0.0
    for rank, cid in enumerate(retrieved_ids[:k], start=1):
        if cid in relevant_ids:
            dcg += 1.0 / math.log2(rank + 1)
    ideal_hits = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(r + 1) for r in range(1, ideal_hits + 1))
    return round(dcg / idcg, 4) if idcg > 0 else 0.0
