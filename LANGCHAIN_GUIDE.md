# LangChain 학습 가이드

FastAPI 프로젝트에 통합된 LangChain RAG 시스템 학습 가이드입니다.

## 목차

1. [시작하기](#시작하기)
2. [프로젝트 구조](#프로젝트-구조)
3. [환경 설정](#환경-설정)
4. [학습 경로](#학습-경로)
5. [API 사용법](#api-사용법)
6. [예제 실행](#예제-실행)
7. [주요 개념](#주요-개념)

---

## 시작하기

### 1. 의존성 설치

```bash
# 가상환경 활성화
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate  # Windows

# 패키지 설치
pip install -r requirements.txt
```

### 2. 환경 변수 설정

`.env.example`을 `.env`로 복사하고 API 키 설정:

```bash
cp .env.example .env
```

`.env` 파일 편집:

```env
# OpenAI API 키 (필수)
OPENAI_API_KEY=your-openai-api-key-here

# LangSmith (선택사항 - 디버깅용)
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=your-langsmith-api-key-here
```

### 3. 서버 실행

```bash
# 개발 모드로 실행
make dev
# 또는
uvicorn src.app.main:app --reload --host 0.0.0.0 --port 8000
```

서버 실행 후:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 프로젝트 구조

```
plate/
├── src/app/
│   ├── langchain/              # LangChain 모듈
│   │   ├── embeddings.py       # 임베딩 설정
│   │   ├── vectorstores.py     # 벡터 스토어 관리
│   │   ├── loaders.py          # 문서 로더
│   │   ├── chains.py           # LangChain 체인
│   │   └── retrievers.py       # 검색기 설정
│   ├── api/
│   │   └── langchain.py        # LangChain API 엔드포인트
│   ├── services/
│   │   └── rag.py              # RAG 비즈니스 로직
│   └── models/
│       └── langchain.py        # 요청/응답 모델
├── examples/                    # 학습 예제
│   ├── 01_basic/               # 기본 개념
│   ├── 02_chains/              # 체인 구성
│   ├── 03_rag/                 # RAG 구현
│   └── 04_advanced/            # 고급 기능 & API 테스트
└── data/                        # 데이터 저장소
    └── documents/              # 업로드된 문서
```

---

## 환경 설정

### OpenAI API 키 발급

1. https://platform.openai.com/ 접속
2. API Keys 메뉴에서 새 키 생성
3. `.env` 파일에 키 입력

### LangSmith (선택사항)

디버깅 및 추적을 위한 도구:

1. https://smith.langchain.com/ 접속
2. API 키 발급
3. `.env`에 설정:
   ```env
   LANGCHAIN_TRACING_V2=true
   LANGCHAIN_API_KEY=your-key
   LANGCHAIN_PROJECT=plate-langchain
   ```

---

## 학습 경로

### 단계 1: 기본 개념 (examples/01_basic/)

**학습 목표**: LangChain의 기본 구성 요소 이해

```bash
# 간단한 LLM 호출
python examples/01_basic/simple_chat.py

# 프롬프트 템플릿 활용
python examples/01_basic/prompt_template.py
```

**핵심 개념**:
- LLM 모델 초기화
- 프롬프트 템플릿
- 메시지 구조 (SystemMessage, HumanMessage)

### 단계 2: 체인 구성 (examples/02_chains/)

**학습 목표**: LCEL을 사용한 체인 구성 방법

```bash
# LCEL 체인
python examples/02_chains/lcel_chain.py
```

**핵심 개념**:
- LCEL (LangChain Expression Language)
- 순차적 체인
- 병렬 체인
- `|` 연산자를 통한 체인 연결

### 단계 3: RAG 구현 (examples/03_rag/)

**학습 목표**: RAG 시스템 구축 및 벡터 검색

```bash
# 기본 RAG
python examples/03_rag/basic_rag.py

# 벡터 스토어 활용
python examples/03_rag/vectorstore_example.py
```

**핵심 개념**:
- 문서 로딩 및 분할
- 벡터 임베딩
- 유사도 검색
- RAG 체인 구성

### 단계 4: API 통합 (examples/04_advanced/)

**학습 목표**: FastAPI와 LangChain 통합

```bash
# 서버를 먼저 실행한 후
make dev

# 다른 터미널에서 API 테스트
python examples/04_advanced/api_test.py
```

**핵심 개념**:
- FastAPI 라우터 통합
- 서비스 레이어 패턴
- RESTful API 설계

---

## API 사용법

### 1. 기본 채팅

```bash
curl -X POST "http://localhost:8000/langchain/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "LangChain이 무엇인가요?",
    "temperature": 0.7
  }'
```

### 2. 문서 업로드

```bash
curl -X POST "http://localhost:8000/langchain/documents/upload" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "FastAPI는 Python 웹 프레임워크입니다...",
    "metadata": {"source": "manual", "type": "tutorial"},
    "chunk_size": 1000,
    "chunk_overlap": 200
  }'
```

### 3. RAG 질의응답

```bash
curl -X POST "http://localhost:8000/langchain/rag/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "FastAPI의 특징은?",
    "top_k": 4,
    "temperature": 0.7
  }'
```

### 4. 문서 목록 조회

```bash
curl -X GET "http://localhost:8000/langchain/documents"
```

### 5. 컬렉션 삭제 (개발용)

```bash
curl -X DELETE "http://localhost:8000/langchain/documents/collection"
```

---

## 예제 실행

### 기본 예제

```bash
# 1. 간단한 채팅
python examples/01_basic/simple_chat.py

# 2. 프롬프트 템플릿
python examples/01_basic/prompt_template.py

# 3. LCEL 체인
python examples/02_chains/lcel_chain.py

# 4. 기본 RAG
python examples/03_rag/basic_rag.py

# 5. 벡터 스토어
python examples/03_rag/vectorstore_example.py
```

### API 테스트

```bash
# 서버 실행 (터미널 1)
make dev

# API 테스트 (터미널 2)
python examples/04_advanced/api_test.py
```

---

## 주요 개념

### 1. LLM (Large Language Model)

OpenAI GPT 모델을 사용하여 텍스트 생성:

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.7,
)
```

### 2. 프롬프트 템플릿

동적 프롬프트 생성:

```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "당신은 {role}입니다."),
    ("human", "{question}"),
])
```

### 3. LCEL (LangChain Expression Language)

체인을 간결하게 구성:

```python
chain = prompt | llm | output_parser
result = chain.invoke({"role": "선생님", "question": "안녕하세요"})
```

### 4. 임베딩 (Embeddings)

텍스트를 벡터로 변환:

```python
from langchain_openai import OpenAIEmbeddings

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vector = embeddings.embed_query("안녕하세요")
```

### 5. 벡터 스토어 (Vector Store)

문서를 벡터로 저장하고 검색:

```python
from langchain_community.vectorstores import Chroma

vectorstore = Chroma(
    collection_name="my_docs",
    embedding_function=embeddings,
)
```

### 6. RAG (Retrieval-Augmented Generation)

검색 + 생성:

1. **문서 분할**: 긴 문서를 작은 청크로 분할
2. **벡터화**: 각 청크를 벡터로 변환하여 저장
3. **검색**: 질문과 유사한 청크 검색
4. **생성**: 검색된 청크를 컨텍스트로 LLM에 전달

```python
# RAG 체인 구성
retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
rag_chain = create_rag_chain_with_sources(retriever)

# 질의
result = rag_chain({"question": "FastAPI란?"})
```

---

## 다음 단계

### 학습 자료

- [LangChain 공식 문서](https://python.langchain.com/)
- [OpenAI API 문서](https://platform.openai.com/docs)
- [FastAPI 문서](https://fastapi.tiangolo.com/)

### 추가 기능 구현

1. **에이전트**: 도구를 사용하는 자율 에이전트
2. **메모리**: 대화 기록 관리
3. **스트리밍**: 실시간 응답 스트리밍
4. **파일 업로드**: PDF, DOCX 파일 직접 업로드
5. **하이브리드 검색**: 키워드 + 벡터 검색 결합

### 프로덕션 고려사항

- 벡터 DB를 Chroma 대신 Pinecone, Weaviate 등 사용
- 캐싱 전략 구현
- 에러 핸들링 강화
- 로깅 및 모니터링
- 보안 (API 키 관리, 인증)

---

## 문제 해결

### OpenAI API 오류

```
Error: OpenAI API key is not set
```

→ `.env` 파일에 `OPENAI_API_KEY` 설정 확인

### Chroma DB 오류

```
Error: Could not connect to Chroma
```

→ `data/chroma_db` 디렉토리 삭제 후 재시도

### 임포트 오류

```
ModuleNotFoundError: No module named 'langchain'
```

→ `pip install -r requirements.txt` 실행

---

## 지원

문제가 있거나 질문이 있으면:

1. GitHub Issues 등록
2. 예제 코드 참고
3. LangChain 공식 문서 확인

Happy Learning! 🚀
