"""
LangChain API endpoints.

LangChain 기능을 위한 REST API 엔드포인트
"""

from fastapi import APIRouter, HTTPException
from typing import List

from ..models.langchain import (
    ChatRequest,
    ChatResponse,
    DocumentUploadRequest,
    DocumentUploadResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    DocumentInfo,
    DocumentListResponse,
)
from ..services.rag import get_rag_service
from ..langchain.chains import create_chat_chain

router = APIRouter(prefix="/langchain", tags=["LangChain"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    기본 LLM 채팅

    간단한 프롬프트 기반 LLM 대화
    """
    try:
        chain = create_chat_chain(temperature=request.temperature)
        response = chain.invoke({"message": request.message})

        return ChatResponse(
            response=response,
            model="gpt-4o-mini",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(request: DocumentUploadRequest):
    """
    문서 업로드 및 벡터화

    문서를 업로드하여 벡터 데이터베이스에 저장
    """
    try:
        rag_service = get_rag_service()
        result = rag_service.upload_document(
            content=request.content,
            metadata=request.metadata,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap,
        )

        return DocumentUploadResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rag/query", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest):
    """
    RAG 기반 질의응답

    벡터 데이터베이스에서 관련 문서를 검색하고 LLM으로 답변 생성
    """
    try:
        rag_service = get_rag_service()
        result = rag_service.query(
            query=request.query,
            top_k=request.top_k,
            temperature=request.temperature,
        )

        return RAGQueryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=DocumentListResponse)
async def get_documents():
    """
    저장된 문서 목록 조회

    벡터 데이터베이스에 저장된 문서 목록 반환
    """
    try:
        rag_service = get_rag_service()
        documents = rag_service.get_documents()

        document_infos = [
            DocumentInfo(
                id=doc["id"],
                content=doc["content"],
                metadata=doc["metadata"],
                created_at=doc["created_at"],
            )
            for doc in documents
        ]

        return DocumentListResponse(
            documents=document_infos,
            total=len(document_infos),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/collection")
async def delete_collection():
    """
    문서 컬렉션 삭제

    벡터 데이터베이스의 모든 문서 삭제 (개발/테스트용)
    """
    try:
        rag_service = get_rag_service()
        rag_service.delete_collection()
        return {"message": "Collection deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
