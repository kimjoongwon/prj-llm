"""
============================================================================
Step 1: 기본 설정 및 문서 로딩
============================================================================

학습 목표:
1. OpenAI LLM 및 임베딩 모델 초기화
2. PDF 문서 로딩 및 처리
3. 텍스트 청킹 전략 이해
4. FAISS 벡터 인덱스 구축

핵심 개념:
- 청크 크기(chunk_size) vs 오버랩(chunk_overlap)
- 임베딩 모델 선택 (text-embedding-3-small vs large)
- FAISS 인덱스 저장 및 로드
- 메타데이터 enrichment

============================================================================
"""

import os
from dotenv import load_dotenv
from typing import List

# LangChain Core
from langchain_core.documents import Document

# LangChain Components
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 환경 변수 로드
load_dotenv()


class BasicRAGSetup:
    """
    RAG 시스템의 기본 설정 클래스

    이 클래스는 RAG 시스템의 핵심 구성 요소를 초기화합니다:
    - LLM (Large Language Model)
    - 임베딩 모델
    - 텍스트 스플리터
    - 벡터 스토어
    """

    def __init__(
        self,
        openai_api_key: str,
        model_name: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        """
        기본 RAG 시스템 초기화

        Args:
            openai_api_key: OpenAI API 키
            model_name: 사용할 LLM 모델명 (gpt-4o, gpt-4o-mini 등)
            embedding_model: 임베딩 모델명
            chunk_size: 텍스트 청크 크기 (토큰 수)
            chunk_overlap: 청크 간 오버랩 크기
        """
        print("=" * 80)
        print("Step 1: 기본 RAG 시스템 초기화")
        print("=" * 80)

        # 1. LLM 초기화
        print("\n1️⃣ LLM 모델 초기화...")
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.0,  # 0.0 = 결정론적 (일관된 답변)
            api_key=openai_api_key
        )
        print(f"   ✓ 모델: {model_name}")
        print(f"   ✓ Temperature: 0.0 (결정론적)")

        # 2. 임베딩 모델 초기화
        print("\n2️⃣ 임베딩 모델 초기화...")
        self.embeddings = OpenAIEmbeddings(
            model=embedding_model,
            api_key=openai_api_key
        )
        print(f"   ✓ 모델: {embedding_model}")

        # 임베딩 모델 비교 정보 출력
        if "large" in embedding_model:
            print("   💡 text-embedding-3-large:")
            print("      - 차원: 3072")
            print("      - 정확도: 높음")
            print("      - 비용: 높음")
        else:
            print("   💡 text-embedding-3-small:")
            print("      - 차원: 1536")
            print("      - 정확도: 중간")
            print("      - 비용: 낮음 (추천)")

        # 3. 텍스트 스플리터 초기화
        print("\n3️⃣ 텍스트 스플리터 초기화...")
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            # 구분자 우선순위 (위에서 아래로)
            separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""],
            length_function=len,
        )
        print(f"   ✓ Chunk Size: {chunk_size}")
        print(f"   ✓ Chunk Overlap: {chunk_overlap}")
        print(f"   💡 청킹 전략:")
        print(f"      - 단락(\\n\\n) → 문장(.) → 단어( ) 순으로 분할")
        print(f"      - 오버랩으로 컨텍스트 연속성 유지")

        self.vectorstore = None

        print("\n✅ 기본 설정 완료!\n")

    def load_documents(self, file_path: str) -> List[Document]:
        """
        문서 파일 로딩

        Args:
            file_path: PDF 또는 TXT 파일 경로

        Returns:
            Document 객체 리스트
        """
        print("=" * 80)
        print(f"문서 로딩: {file_path}")
        print("=" * 80)

        if not os.path.exists(file_path):
            print(f"\n⚠️  파일이 존재하지 않습니다: {file_path}")
            print("   샘플 텍스트로 대체합니다.\n")

            # 샘플 문서 생성
            sample_text = """
            LangChain은 대규모 언어 모델(LLM)을 활용한 애플리케이션 개발 프레임워크입니다.

            LangChain의 주요 구성 요소는 다음과 같습니다:
            1. Models: OpenAI GPT, Anthropic Claude 등 다양한 LLM 지원
            2. Prompts: 프롬프트 템플릿 관리 및 few-shot learning
            3. Chains: 여러 컴포넌트를 연결하여 복잡한 워크플로우 구성
            4. Agents: 자율적으로 도구를 선택하고 실행하는 에이전트
            5. Memory: 대화 기록 관리 및 컨텍스트 유지

            RAG (Retrieval-Augmented Generation)는 LangChain의 핵심 기능입니다.
            RAG는 외부 지식을 검색하여 LLM의 답변을 보강합니다.
            벡터 데이터베이스를 사용하여 관련 문서를 검색하고,
            검색된 문서를 컨텍스트로 제공하여 더 정확한 답변을 생성합니다.

            FastAPI는 Python 기반의 현대적인 웹 프레임워크입니다.
            타입 힌트를 활용한 자동 검증과 비동기 처리를 지원합니다.
            Swagger UI와 ReDoc을 통한 자동 API 문서 생성이 특징입니다.
            """

            return [Document(
                page_content=sample_text,
                metadata={"source": "sample_text", "type": "demo"}
            )]

        # 파일 확장자에 따라 로더 선택
        if file_path.endswith('.pdf'):
            print("📄 PDF 파일 로딩 중...")
            loader = PyPDFLoader(file_path)
        elif file_path.endswith('.txt'):
            print("📝 텍스트 파일 로딩 중...")
            loader = TextLoader(file_path, encoding='utf-8')
        else:
            raise ValueError(f"지원하지 않는 파일 형식: {file_path}")

        documents = loader.load()
        print(f"   ✓ {len(documents)} 페이지/문서 로드 완료")

        # 문서 정보 출력
        total_chars = sum(len(doc.page_content) for doc in documents)
        print(f"   ✓ 총 문자 수: {total_chars:,}")
        print(f"   ✓ 평균 문자 수/페이지: {total_chars // len(documents):,}")

        return documents

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        문서 청킹 (분할)

        왜 청킹이 필요한가?
        - LLM 컨텍스트 윈도우 제한 (예: GPT-4는 128K 토큰)
        - 검색 정확도 향상 (작은 청크가 더 정확한 매칭)
        - 비용 절감 (관련 청크만 전송)

        Args:
            documents: 원본 문서 리스트

        Returns:
            청크된 문서 리스트
        """
        print("\n" + "=" * 80)
        print("문서 청킹")
        print("=" * 80)

        print("\n✂️  문서 분할 중...")
        chunks = self.text_splitter.split_documents(documents)

        print(f"   ✓ {len(chunks)} 청크 생성 완료")

        # 청크 크기 분석
        chunk_sizes = [len(chunk.page_content) for chunk in chunks]
        avg_size = sum(chunk_sizes) / len(chunk_sizes)
        min_size = min(chunk_sizes)
        max_size = max(chunk_sizes)

        print(f"\n📊 청크 크기 통계:")
        print(f"   - 평균: {avg_size:.0f} 문자")
        print(f"   - 최소: {min_size} 문자")
        print(f"   - 최대: {max_size} 문자")

        # 메타데이터 enrichment (보강)
        print(f"\n🏷️  메타데이터 추가 중...")
        for i, chunk in enumerate(chunks):
            chunk.metadata['chunk_id'] = i
            chunk.metadata['chunk_size'] = len(chunk.page_content)
            chunk.metadata['chunk_index'] = f"{i + 1}/{len(chunks)}"

        print(f"   ✓ 각 청크에 ID, 크기, 인덱스 정보 추가")

        # 샘플 청크 출력
        print(f"\n📝 첫 번째 청크 샘플:")
        print(f"   {'-' * 76}")
        print(f"   {chunks[0].page_content[:200]}...")
        print(f"   {'-' * 76}")
        print(f"   메타데이터: {chunks[0].metadata}")

        return chunks

    def build_vector_index(
        self,
        chunks: List[Document],
        index_path: str = "./faiss_index"
    ):
        """
        FAISS 벡터 인덱스 구축

        FAISS (Facebook AI Similarity Search):
        - Meta에서 개발한 효율적인 유사도 검색 라이브러리
        - 수백만 개의 벡터에서도 빠른 검색
        - CPU/GPU 모두 지원

        Args:
            chunks: 청크된 문서 리스트
            index_path: 인덱스 저장 경로
        """
        print("\n" + "=" * 80)
        print("FAISS 벡터 인덱스 구축")
        print("=" * 80)

        # 기존 인덱스 확인
        if os.path.exists(index_path):
            print(f"\n♻️  기존 인덱스 발견: {index_path}")
            print("   기존 인덱스를 로드합니다...")

            self.vectorstore = FAISS.load_local(
                index_path,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            print("   ✓ 인덱스 로드 완료")
        else:
            print(f"\n🆕 새 인덱스 생성 중...")
            print(f"   {len(chunks)} 청크를 임베딩합니다...")
            print("   ⏳ 시간이 걸릴 수 있습니다 (OpenAI API 호출)")

            # 벡터 인덱스 생성
            self.vectorstore = FAISS.from_documents(
                chunks,
                self.embeddings
            )

            # 인덱스 저장
            print(f"\n💾 인덱스 저장 중: {index_path}")
            self.vectorstore.save_local(index_path)
            print("   ✓ 인덱스 저장 완료")

        # 인덱스 정보 출력
        print(f"\n📊 벡터 인덱스 정보:")
        print(f"   - 총 벡터 수: {len(chunks)}")
        print(f"   - 임베딩 차원: {len(self.embeddings.embed_query('test'))}")
        print(f"   - 저장 경로: {index_path}")

        print("\n✅ 벡터 인덱스 준비 완료!")


def main():
    """
    Step 1 실행 예제
    """
    # API 키 확인
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("⚠️  OPENAI_API_KEY 환경 변수를 설정하세요!")
        print("예: export OPENAI_API_KEY='your-api-key'")
        return

    # RAG 시스템 초기화
    rag = BasicRAGSetup(
        openai_api_key=api_key,
        chunk_size=500,  # 작은 청크 (더 정확한 검색)
        chunk_overlap=100,  # 20% 오버랩
    )

    # 문서 로딩 (샘플 텍스트 사용)
    documents = rag.load_documents("non_existent_file.pdf")

    # 문서 청킹
    chunks = rag.chunk_documents(documents)

    # 벡터 인덱스 구축
    rag.build_vector_index(chunks, index_path="./step1_faiss_index")

    print("\n" + "=" * 80)
    print("🎉 Step 1 완료!")
    print("=" * 80)
    print("\n다음 단계: step2_vector_search.py")
    print("벡터 검색과 리랭킹을 학습합니다.\n")


if __name__ == "__main__":
    main()
