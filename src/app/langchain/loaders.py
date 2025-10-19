"""
Document loaders for LangChain.

다양한 형식의 문서 로딩
"""

from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
)
from langchain.text_splitter import RecursiveCharacterTextSplitter


class DocumentLoader:
    """문서 로더 클래스"""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        문서 로더 초기화

        Args:
            chunk_size: 청크 크기
            chunk_overlap: 청크 오버랩
        """
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

    def load_from_text(
        self, text: str, metadata: dict = None
    ) -> List[Document]:
        """
        텍스트로부터 문서 로드

        Args:
            text: 문서 텍스트
            metadata: 문서 메타데이터

        Returns:
            Document 객체 리스트
        """
        document = Document(page_content=text, metadata=metadata or {})
        return self.text_splitter.split_documents([document])

    def load_from_file(self, file_path: str) -> List[Document]:
        """
        파일로부터 문서 로드

        Args:
            file_path: 파일 경로

        Returns:
            Document 객체 리스트

        Raises:
            ValueError: 지원하지 않는 파일 형식
        """
        if file_path.endswith(".pdf"):
            loader = PyPDFLoader(file_path)
        elif file_path.endswith(".docx"):
            loader = Docx2txtLoader(file_path)
        elif file_path.endswith(".txt"):
            loader = TextLoader(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_path}")

        documents = loader.load()
        return self.text_splitter.split_documents(documents)


def create_document_loader(
    chunk_size: int = 1000, chunk_overlap: int = 200
) -> DocumentLoader:
    """
    문서 로더 생성

    Args:
        chunk_size: 청크 크기
        chunk_overlap: 청크 오버랩

    Returns:
        DocumentLoader 인스턴스
    """
    return DocumentLoader(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
