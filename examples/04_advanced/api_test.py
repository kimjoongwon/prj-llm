"""
FastAPI + LangChain API 테스트 예제

구현한 API 엔드포인트를 테스트하는 스크립트
"""

import requests
import json


BASE_URL = "http://localhost:8000"


def test_chat():
    """기본 채팅 API 테스트"""
    print("=== 채팅 API 테스트 ===\n")

    url = f"{BASE_URL}/langchain/chat"
    payload = {
        "message": "LangChain의 주요 구성 요소를 설명해주세요.",
        "temperature": 0.7,
    }

    response = requests.post(url, json=payload)
    result = response.json()

    print(f"질문: {payload['message']}\n")
    print(f"답변:\n{result['response']}\n")
    print(f"모델: {result['model']}\n")
    print("-" * 80 + "\n")


def test_document_upload():
    """문서 업로드 API 테스트"""
    print("=== 문서 업로드 API 테스트 ===\n")

    url = f"{BASE_URL}/langchain/documents/upload"

    # 샘플 문서 업로드
    documents = [
        {
            "content": """
            FastAPI는 Python 3.6+를 위한 현대적이고 빠른 웹 프레임워크입니다.
            주요 특징은 다음과 같습니다:
            1. 빠른 성능: Starlette과 Pydantic 기반으로 매우 높은 성능
            2. 자동 문서화: Swagger UI와 ReDoc 자동 생성
            3. 타입 안전성: Python 타입 힌트를 활용한 검증
            4. 비동기 지원: async/await를 통한 비동기 처리
            """,
            "metadata": {"source": "fastapi_docs", "type": "framework"},
        },
        {
            "content": """
            LangChain은 LLM 기반 애플리케이션 개발 프레임워크입니다.
            핵심 개념:
            1. Components: 프롬프트, LLM, 출력 파서 등
            2. Chains: 여러 컴포넌트를 연결
            3. Agents: 동적으로 도구를 선택하고 실행
            4. Memory: 대화 기록 관리
            5. Callbacks: 실행 과정 모니터링
            """,
            "metadata": {"source": "langchain_docs", "type": "framework"},
        },
    ]

    for i, doc in enumerate(documents, 1):
        payload = {
            "content": doc["content"],
            "metadata": doc["metadata"],
            "chunk_size": 500,
            "chunk_overlap": 100,
        }

        response = requests.post(url, json=payload)
        result = response.json()

        print(f"문서 {i} 업로드 완료:")
        print(f"  - Document ID: {result['document_id']}")
        print(f"  - 생성된 청크 수: {result['chunks_created']}")
        print(f"  - 메시지: {result['message']}\n")

    print("-" * 80 + "\n")


def test_rag_query():
    """RAG 질의응답 API 테스트"""
    print("=== RAG 질의응답 API 테스트 ===\n")

    url = f"{BASE_URL}/langchain/rag/query"

    queries = [
        "FastAPI의 주요 특징은 무엇인가요?",
        "LangChain의 핵심 개념을 설명해주세요.",
        "비동기 처리에 대해 설명해주세요.",
    ]

    for query in queries:
        payload = {
            "query": query,
            "top_k": 3,
            "temperature": 0.7,
        }

        response = requests.post(url, json=payload)
        result = response.json()

        print(f"질문: {query}\n")
        print(f"답변:\n{result['answer']}\n")

        print("참조 문서:")
        for i, doc in enumerate(result["source_documents"], 1):
            print(f"  [{i}] {doc['content'][:100]}...")
            print(f"      메타데이터: {doc['metadata']}")

        print("\n" + "-" * 80 + "\n")


def test_get_documents():
    """문서 목록 조회 API 테스트"""
    print("=== 문서 목록 조회 API 테스트 ===\n")

    url = f"{BASE_URL}/langchain/documents"
    response = requests.get(url)
    result = response.json()

    print(f"전체 문서 수: {result['total']}\n")

    for i, doc in enumerate(result["documents"], 1):
        print(f"문서 {i}:")
        print(f"  - ID: {doc['id']}")
        print(f"  - 내용: {doc['content'][:100]}...")
        print(f"  - 메타데이터: {doc['metadata']}")
        print(f"  - 생성 시간: {doc['created_at']}\n")

    print("-" * 80 + "\n")


def main():
    """메인 함수"""
    print("FastAPI 서버가 http://localhost:8000 에서 실행 중이어야 합니다.\n")
    print("=" * 80 + "\n")

    try:
        # 1. 채팅 테스트
        test_chat()

        # 2. 문서 업로드
        test_document_upload()

        # 3. 문서 목록 조회
        test_get_documents()

        # 4. RAG 질의응답
        test_rag_query()

        print("모든 테스트 완료!")

    except requests.exceptions.ConnectionError:
        print("오류: FastAPI 서버에 연결할 수 없습니다.")
        print("서버를 먼저 실행해주세요: make dev 또는 uvicorn src.app.main:app --reload")
    except Exception as e:
        print(f"오류 발생: {e}")


if __name__ == "__main__":
    main()
