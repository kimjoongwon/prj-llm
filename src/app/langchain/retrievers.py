"""
Retrievers configuration for LangChain.

문서 검색기 설정 및 관리
"""

from typing import Optional
from langchain_core.retrievers import BaseRetriever
from langchain_core.vectorstores import VectorStore


def create_retriever(
    vectorstore: VectorStore,
    search_type: str = "similarity",
    search_kwargs: Optional[dict] = None,
) -> BaseRetriever:
    """
    검색기 생성

    Args:
        vectorstore: 벡터 스토어
        search_type: 검색 타입 ("similarity", "mmr", "similarity_score_threshold")
        search_kwargs: 검색 설정 (예: {"k": 4})

    Returns:
        BaseRetriever 인스턴스
    """
    if search_kwargs is None:
        search_kwargs = {"k": 4}

    return vectorstore.as_retriever(
        search_type=search_type,
        search_kwargs=search_kwargs,
    )


def create_mmr_retriever(
    vectorstore: VectorStore,
    k: int = 4,
    fetch_k: int = 20,
    lambda_mult: float = 0.5,
) -> BaseRetriever:
    """
    MMR(Maximal Marginal Relevance) 검색기 생성
    다양성을 고려한 검색

    Args:
        vectorstore: 벡터 스토어
        k: 반환할 문서 개수
        fetch_k: 초기 검색 문서 개수
        lambda_mult: 다양성 가중치 (0: 다양성 중심, 1: 유사도 중심)

    Returns:
        BaseRetriever 인스턴스
    """
    return vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={
            "k": k,
            "fetch_k": fetch_k,
            "lambda_mult": lambda_mult,
        },
    )
