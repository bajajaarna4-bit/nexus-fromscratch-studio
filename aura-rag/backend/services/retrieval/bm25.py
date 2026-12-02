import math
import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def score_bm25(
    query: str,
    documents: list[tuple[str, str]],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[tuple[str, float]]:
    """Compute BM25 scores for a list of (doc_id, text) tuples."""
    if not documents:
        return []

    q_tokens = tokenize(query)
    if not q_tokens:
        return [(doc_id, 0.0) for doc_id, _ in documents]

    tokenized_docs = [(doc_id, tokenize(text)) for doc_id, text in documents]
    n_docs = len(tokenized_docs)
    avgdl = sum(len(toks) for _, toks in tokenized_docs) / max(1, n_docs)

    df: Counter[str] = Counter()
    for _, toks in tokenized_docs:
        for t in set(toks):
            df[t] += 1

    scores: list[tuple[str, float]] = []
    for doc_id, toks in tokenized_docs:
        tf = Counter(toks)
        dl = len(toks)
        score = 0.0
        for qt in q_tokens:
            if qt not in tf:
                continue
            idf = math.log((n_docs - df[qt] + 0.5) / (df[qt] + 0.5) + 1.0)
            freq = tf[qt]
            denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            score += idf * ((freq * (k1 + 1.0)) / max(1e-9, denom))
        scores.append((doc_id, score))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores
