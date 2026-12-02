from domain.interfaces.reranker_provider import IRerankerProvider
from infrastructure.rerankers.lexical_reranker import LexicalCrossEncoderReranker


def get_reranker_provider() -> IRerankerProvider:
    return LexicalCrossEncoderReranker()
