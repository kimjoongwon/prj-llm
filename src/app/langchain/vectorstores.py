"""
Vector store management for LangChain.

벡터 데이터베이스 설정 및 관리
"""

import os
from typing import Optional, List
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from .embeddings import get_embeddings_model


class VectorStoreManager:
    """벡터 스토어 관리자 클래스"""

    def __init__(
        self,
        collection_name: str = "plate_documents",
        persist_directory: Optional[str] = None,
        embeddings: Optional[Embeddings] = None,
    ):
        """
        벡터 스토어 매니저 초기화

        Args:
            collection_name: 컬렉션 이름
            persist_directory: 벡터 DB 저장 경로
            embeddings: 임베딩 모델 (없으면 기본값 사용)
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory or os.getenv(
            "VECTOR_DB_PATH", "./data/chroma_db"
        )
        self.embeddings = embeddings or get_embeddings_model()
        self._vectorstore: Optional[Chroma] = None

    def get_vectorstore(self) -> Chroma:
        """
        벡터 스토어 인스턴스 반환

        Returns:
            Chroma 벡터 스토어 인스턴스
        """
        if self._vectorstore is None:
            self._vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=self.persist_directory,
            )

        return self._vectorstore

    def add_documents(self, documents: List[Document]) -> List[str]:
        """
        문서를 벡터 스토어에 추가

        Args:
            documents: 추가할 Document 객체 리스트

        Returns:
            추가된 문서의 ID 리스트
        """
        vectorstore = self.get_vectorstore()
        return vectorstore.add_documents(documents)

    def similarity_search(
        self, query: str, k: int = 4, **kwargs
    ) -> List[Document]:
        """
        유사도 검색

        Args:
            query: 검색 쿼리
            k: 반환할 문서 개수
            **kwargs: 추가 검색 옵션

        Returns:
            유사한 Document 객체 리스트
        """
        vectorstore = self.get_vectorstore()
        return vectorstore.similarity_search(query, k=k, **kwargs)

    def delete_collection(self):
        """컬렉션 삭제"""
        if self._vectorstore is not None:
            self._vectorstore.delete_collection()
            self._vectorstore = None


def create_vectorstore(
    collection_name: str = "plate_documents",
    persist_directory: Optional[str] = None,
) -> VectorStoreManager:
    """
    벡터 스토어 매니저 생성

    Args:
        collection_name: 컬렉션 이름
        persist_directory: 벡터 DB 저장 경로

    Returns:
        VectorStoreManager 인스턴스
    """
    return VectorStoreManager(
        collection_name=collection_name,
        persist_directory=persist_directory,
    )
