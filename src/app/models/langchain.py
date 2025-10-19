"""
Pydantic models for LangChain API requests and responses.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """기본 LLM 채팅 요청"""

    message: str = Field(..., description="사용자 메시지")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="모델 온도")
    max_tokens: Optional[int] = Field(default=None, description="최대 토큰 수")


class ChatResponse(BaseModel):
    """기본 LLM 채팅 응답"""

    response: str = Field(..., description="모델 응답")
    model: str = Field(..., description="사용된 모델명")


class DocumentUploadRequest(BaseModel):
    """문서 업로드 요청"""

    content: str = Field(..., description="문서 내용")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="문서 메타데이터")
    chunk_size: int = Field(default=1000, description="청크 크기")
    chunk_overlap: int = Field(default=200, description="청크 오버랩")


class DocumentUploadResponse(BaseModel):
    """문서 업로드 응답"""

    document_id: str = Field(..., description="문서 ID")
    chunks_created: int = Field(..., description="생성된 청크 수")
    message: str = Field(..., description="처리 메시지")


class RAGQueryRequest(BaseModel):
    """RAG 질의 요청"""

    query: str = Field(..., description="질의 내용")
    top_k: int = Field(default=4, ge=1, le=10, description="검색할 문서 개수")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="모델 온도")


class RAGQueryResponse(BaseModel):
    """RAG 질의 응답"""

    answer: str = Field(..., description="생성된 답변")
    source_documents: List[Dict[str, Any]] = Field(..., description="참조 문서 목록")
    model: str = Field(..., description="사용된 모델명")


class DocumentInfo(BaseModel):
    """문서 정보"""

    id: str = Field(..., description="문서 ID")
    content: str = Field(..., description="문서 내용 (일부)")
    metadata: Dict[str, Any] = Field(..., description="문서 메타데이터")
    created_at: str = Field(..., description="생성 시간")


class DocumentListResponse(BaseModel):
    """문서 목록 응답"""

    documents: List[DocumentInfo] = Field(..., description="문서 목록")
    total: int = Field(..., description="전체 문서 수")
