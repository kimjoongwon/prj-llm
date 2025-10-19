"""
RAG (Retrieval-Augmented Generation) service layer.

RAG 비즈니스 로직
"""

import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

from langchain_core.documents import Document

from ..langchain.vectorstores import VectorStoreManager, create_vectorstore
from ..langchain.loaders import DocumentLoader, create_document_loader
from ..langchain.retrievers import create_retriever
from ..langchain.chains import create_rag_chain_with_sources


class RAGService:
    """RAG 서비스 클래스"""

    def __init__(
        self,
        collection_name: str = "plate_documents",
        persist_directory: Optional[str] = None,
    ):
        """
        RAG 서비스 초기화

        Args:
            collection_name: 컬렉션 이름
            persist_directory: 벡터 DB 저장 경로
        """
        self.vectorstore_manager = create_vectorstore(
            collection_name=collection_name,
            persist_directory=persist_directory,
        )
        self.document_loader = create_document_loader()
        self._document_registry: Dict[str, Dict[str, Any]] = {}

    def upload_document(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Dict[str, Any]:
        """
        문서 업로드 및 벡터화

        Args:
            content: 문서 내용
            metadata: 문서 메타데이터
            chunk_size: 청크 크기
            chunk_overlap: 청크 오버랩

        Returns:
            업로드 결과 딕셔너리
        """
        # 문서 ID 생성
        document_id = str(uuid.uuid4())
        created_at = datetime.now().isoformat()

        # 메타데이터 설정
        doc_metadata = metadata or {}
        doc_metadata.update(
            {
                "document_id": document_id,
                "created_at": created_at,
            }
        )

        # 문서 로더 생성 및 문서 분할
        loader = create_document_loader(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        documents = loader.load_from_text(content, doc_metadata)

        # 벡터 스토어에 문서 추가
        self.vectorstore_manager.add_documents(documents)

        # 문서 레지스트리에 등록
        self._document_registry[document_id] = {
            "id": document_id,
            "content": content[:200] + "..." if len(content) > 200 else content,
            "metadata": doc_metadata,
            "created_at": created_at,
            "chunks_created": len(documents),
        }

        return {
            "document_id": document_id,
            "chunks_created": len(documents),
            "message": f"Document uploaded successfully with {len(documents)} chunks",
        }

    def query(
        self,
        query: str,
        top_k: int = 4,
        temperature: float = 0.7,
        model: str = "gpt-4o-mini",
    ) -> Dict[str, Any]:
        """
        RAG 기반 질의응답

        Args:
            query: 질의 내용
            top_k: 검색할 문서 개수
            temperature: 모델 온도
            model: 사용할 모델명

        Returns:
            답변 및 출처 문서
        """
        # Retriever 생성
        vectorstore = self.vectorstore_manager.get_vectorstore()
        retriever = create_retriever(
            vectorstore=vectorstore,
            search_kwargs={"k": top_k},
        )

        # RAG 체인 생성 및 실행
        rag_chain = create_rag_chain_with_sources(
            retriever=retriever,
            temperature=temperature,
            model=model,
        )

        result = rag_chain({"question": query})

        # 출처 문서 포맷팅
        source_documents = [
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
            }
            for doc in result["source_documents"]
        ]

        return {
            "answer": result["answer"],
            "source_documents": source_documents,
            "model": model,
        }

    def get_documents(self) -> List[Dict[str, Any]]:
        """
        등록된 문서 목록 조회

        Returns:
            문서 정보 리스트
        """
        return list(self._document_registry.values())

    def delete_collection(self):
        """컬렉션 삭제"""
        self.vectorstore_manager.delete_collection()
        self._document_registry.clear()


# 싱글톤 인스턴스
_rag_service_instance: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """
    RAG 서비스 인스턴스 가져오기 (싱글톤)

    Returns:
        RAGService 인스턴스
    """
    global _rag_service_instance
    if _rag_service_instance is None:
        _rag_service_instance = RAGService()
    return _rag_service_instance
