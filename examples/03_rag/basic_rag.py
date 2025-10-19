"""
기본 RAG 예제

벡터 스토어를 사용한 RAG(Retrieval-Augmented Generation) 구현
"""

import os
import sys

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from dotenv import load_dotenv
from src.app.langchain.embeddings import get_embeddings_model
from src.app.langchain.vectorstores import create_vectorstore
from src.app.langchain.loaders import create_document_loader
from src.app.langchain.retrievers import create_retriever
from src.app.langchain.chains import create_rag_chain_with_sources

# 환경 변수 로드
load_dotenv()


def main():
    """메인 함수"""
    print("=== 기본 RAG 예제 ===\n")

    # 1. 샘플 문서 준비
    documents_content = [
        """
        LangChain은 대규모 언어 모델(LLM)을 활용한 애플리케이션 개발을 위한 프레임워크입니다.
        LangChain은 프롬프트 관리, 체인 구성, 데이터 증강 생성 등의 기능을 제공합니다.
        Python과 JavaScript/TypeScript를 지원합니다.
        """,
        """
        RAG(Retrieval-Augmented Generation)는 외부 지식을 검색하여 LLM의 답변을 보강하는 기술입니다.
        벡터 데이터베이스를 사용하여 관련 문서를 검색하고, 검색된 문서를 컨텍스트로 제공합니다.
        이를 통해 LLM이 최신 정보나 특정 도메인 지식을 활용할 수 있게 됩니다.
        """,
        """
        FastAPI는 Python 기반의 현대적인 웹 프레임워크입니다.
        비동기 처리를 지원하며, 자동 API 문서 생성 기능을 제공합니다.
        타입 힌트를 활용한 데이터 검증과 직렬화를 지원합니다.
        """,
    ]

    # 2. 문서 로더 생성 및 문서 분할
    print("1. 문서 로딩 및 분할...\n")
    loader = create_document_loader(chunk_size=200, chunk_overlap=50)

    all_documents = []
    for i, content in enumerate(documents_content):
        docs = loader.load_from_text(
            content,
            metadata={"source": f"document_{i+1}", "type": "educational"},
        )
        all_documents.extend(docs)

    print(f"총 {len(all_documents)}개의 청크 생성됨\n")

    # 3. 벡터 스토어 생성 및 문서 추가
    print("2. 벡터 스토어에 문서 추가...\n")
    vectorstore_manager = create_vectorstore(
        collection_name="rag_example",
        persist_directory="./data/rag_example_db",
    )
    vectorstore_manager.add_documents(all_documents)

    # 4. Retriever 생성
    print("3. Retriever 생성...\n")
    vectorstore = vectorstore_manager.get_vectorstore()
    retriever = create_retriever(vectorstore, search_kwargs={"k": 2})

    # 5. RAG 체인 생성
    print("4. RAG 체인 생성...\n")
    rag_chain = create_rag_chain_with_sources(
        retriever=retriever,
        temperature=0.7,
        model="gpt-4o-mini",
    )

    # 6. 질의응답
    queries = [
        "LangChain이 무엇인가요?",
        "RAG의 동작 원리를 설명해주세요.",
        "FastAPI의 주요 특징은 무엇인가요?",
    ]

    print("=" * 80)
    for query in queries:
        print(f"\n질문: {query}\n")
        result = rag_chain({"question": query})

        print(f"답변:\n{result['answer']}\n")

        print("참조 문서:")
        for i, doc in enumerate(result["source_documents"], 1):
            print(f"  [{i}] {doc.page_content[:100]}...")
            print(f"      출처: {doc.metadata.get('source', 'unknown')}")

        print("-" * 80)

    # 7. 정리
    print("\n벡터 스토어 삭제...")
    vectorstore_manager.delete_collection()
    print("완료!\n")


if __name__ == "__main__":
    main()
