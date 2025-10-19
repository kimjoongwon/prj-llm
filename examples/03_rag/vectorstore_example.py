"""
벡터 스토어 활용 예제

다양한 검색 방법과 메타데이터 필터링
"""

import os
import sys

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from dotenv import load_dotenv
from src.app.langchain.vectorstores import create_vectorstore
from src.app.langchain.loaders import create_document_loader
from src.app.langchain.retrievers import create_retriever, create_mmr_retriever

# 환경 변수 로드
load_dotenv()


def main():
    """메인 함수"""
    print("=== 벡터 스토어 활용 예제 ===\n")

    # 1. 샘플 문서 준비
    documents = [
        {
            "content": "Python은 1991년 귀도 반 로섬이 개발한 프로그래밍 언어입니다.",
            "metadata": {"category": "programming", "language": "python", "year": 1991},
        },
        {
            "content": "Python은 간결하고 읽기 쉬운 문법으로 유명합니다.",
            "metadata": {"category": "programming", "language": "python", "topic": "syntax"},
        },
        {
            "content": "FastAPI는 Python 웹 프레임워크로 높은 성능을 제공합니다.",
            "metadata": {"category": "framework", "language": "python", "name": "fastapi"},
        },
        {
            "content": "JavaScript는 웹 개발의 핵심 언어입니다.",
            "metadata": {"category": "programming", "language": "javascript"},
        },
        {
            "content": "TypeScript는 JavaScript에 타입 시스템을 추가한 언어입니다.",
            "metadata": {"category": "programming", "language": "typescript"},
        },
    ]

    # 2. 벡터 스토어 생성
    print("1. 벡터 스토어 생성 및 문서 추가...\n")
    vectorstore_manager = create_vectorstore(
        collection_name="vectorstore_example",
        persist_directory="./data/vectorstore_example_db",
    )

    loader = create_document_loader()
    for doc in documents:
        docs = loader.load_from_text(doc["content"], doc["metadata"])
        vectorstore_manager.add_documents(docs)

    vectorstore = vectorstore_manager.get_vectorstore()

    # 3. 기본 유사도 검색
    print("2. 기본 유사도 검색\n")
    query = "Python 프로그래밍"
    results = vectorstore.similarity_search(query, k=3)

    print(f"질문: {query}\n")
    for i, doc in enumerate(results, 1):
        print(f"[{i}] {doc.page_content}")
        print(f"    메타데이터: {doc.metadata}\n")

    print("-" * 80 + "\n")

    # 4. 메타데이터 필터링
    print("3. 메타데이터 필터링 검색\n")
    results = vectorstore.similarity_search(
        query,
        k=5,
        filter={"category": "programming", "language": "python"},
    )

    print(f"질문: {query} (필터: category=programming, language=python)\n")
    for i, doc in enumerate(results, 1):
        print(f"[{i}] {doc.page_content}")
        print(f"    메타데이터: {doc.metadata}\n")

    print("-" * 80 + "\n")

    # 5. MMR (Maximal Marginal Relevance) 검색
    print("4. MMR 검색 (다양성 중심)\n")
    retriever = create_mmr_retriever(
        vectorstore,
        k=3,
        fetch_k=5,
        lambda_mult=0.3,  # 낮을수록 다양성 중심
    )

    results = retriever.invoke(query)

    print(f"질문: {query}\n")
    for i, doc in enumerate(results, 1):
        print(f"[{i}] {doc.page_content}")
        print(f"    메타데이터: {doc.metadata}\n")

    print("-" * 80 + "\n")

    # 6. 정리
    print("벡터 스토어 삭제...")
    vectorstore_manager.delete_collection()
    print("완료!\n")


if __name__ == "__main__":
    main()
