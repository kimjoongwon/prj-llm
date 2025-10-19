"""
Embeddings configuration for LangChain.

임베딩 모델 설정 및 관리
"""

import os
from typing import Optional
from langchain_openai import OpenAIEmbeddings


class EmbeddingsManager:
    """임베딩 관리자 클래스"""

    _instance: Optional[OpenAIEmbeddings] = None

    @classmethod
    def get_embeddings(cls, model: str = "text-embedding-3-small") -> OpenAIEmbeddings:
        """
        임베딩 모델 인스턴스 반환 (싱글톤 패턴)

        Args:
            model: 사용할 OpenAI 임베딩 모델명

        Returns:
            OpenAIEmbeddings 인스턴스
        """
        if cls._instance is None:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set")

            cls._instance = OpenAIEmbeddings(
                model=model,
                openai_api_key=api_key,
            )

        return cls._instance

    @classmethod
    def reset(cls):
        """인스턴스 초기화 (테스트용)"""
        cls._instance = None


def get_embeddings_model(model: str = "text-embedding-3-small") -> OpenAIEmbeddings:
    """
    임베딩 모델 가져오기

    Args:
        model: 사용할 OpenAI 임베딩 모델명

    Returns:
        OpenAIEmbeddings 인스턴스
    """
    return EmbeddingsManager.get_embeddings(model)
