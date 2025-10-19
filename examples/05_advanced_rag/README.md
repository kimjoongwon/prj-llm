# 고급 RAG 시스템 학습 가이드

**통합 RAG 시스템 (Unified RAG System)** 을 단계별로 학습하는 튜토리얼입니다.

## 📚 학습 목표

이 시리즈는 다음 5가지 고급 RAG 기술을 단계적으로 학습합니다:

1. **Agentic RAG** - LangGraph 기반 자율 의사결정
2. **멀티모달 RAG** - 텍스트, 이미지, 표 통합 처리
3. **GraphRAG** - 지식 그래프 기반 구조적 검색
4. **하이브리드 검색** - Vector + Keyword + Graph 결합
5. **컨텍스트 엔지니어링** - 동적 프롬프팅 및 최적화

## 🎯 학습 로드맵

### Step 1: 기본 설정 및 문서 로딩 (30분)
**파일**: `step1_basic_setup.py`

**학습 내용**:
- OpenAI LLM 및 임베딩 모델 초기화
- PDF 문서 로딩 (PyPDFLoader)
- 텍스트 청킹 전략 (RecursiveCharacterTextSplitter)
- FAISS 벡터 인덱스 구축

**핵심 개념**:
- 청크 크기 vs 오버랩 트레이드오프
- 임베딩 모델 선택 (text-embedding-3-small vs large)
- 메타데이터 enrichment

**실행**:
```bash
python step1_basic_setup.py
```

---

### Step 2: 벡터 검색 구현 (40분)
**파일**: `step2_vector_search.py`

**학습 내용**:
- FAISS 유사도 검색
- 리랭킹 (FlashRank)
- 컨텍스트 압축
- RAG 체인 구성

**핵심 개념**:
- Top-K 검색 vs Score Threshold
- Cross-Encoder 리랭킹
- Contextual Compression
- 프롬프트 엔지니어링

**실행**:
```bash
python step2_vector_search.py
```

---

### Step 3: GraphRAG 구현 (60분)
**파일**: `step3_graph_rag.py`

**학습 내용**:
- LLMGraphTransformer로 엔티티-관계 추출
- NetworkX 그래프 구축
- 그래프 기반 질의응답
- Cypher-like 쿼리

**핵심 개념**:
- 지식 그래프 vs 벡터 검색
- 엔티티 추출 정확도
- 관계 탐색 (BFS, DFS)
- Microsoft GraphRAG 개념

**실행**:
```bash
python step3_graph_rag.py
```

---

### Step 4: 하이브리드 검색 (50분)
**파일**: `step4_hybrid_search.py`

**학습 내용**:
- Vector + Graph 검색 결합
- RRF (Reciprocal Rank Fusion)
- 결과 병합 전략
- 성능 비교

**핵심 개념**:
- 하이브리드 검색의 장점
- Fusion 알고리즘
- 가중치 조정
- 실무 적용 사례

**실행**:
```bash
python step4_hybrid_search.py
```

---

### Step 5: Agentic RAG (90분)
**파일**: `step5_agentic_rag.py`

**학습 내용**:
- LangGraph 워크플로우 구축
- 쿼리 라우팅 (Vector/Graph/Hybrid)
- 문서 관련성 평가
- 반복적 쿼리 개선

**핵심 개념**:
- StateGraph vs MessageGraph
- 조건부 엣지 (Conditional Edges)
- 도구 선택 자동화
- Self-Reflection

**실행**:
```bash
python step5_agentic_rag.py
```

---

### Step 6: 전체 통합 시스템 (60분)
**파일**: `step6_full_integration.py`

**학습 내용**:
- 5가지 기술 통합
- 프로덕션급 에러 핸들링
- 비용 최적화
- 평가 메트릭

**핵심 개념**:
- 시스템 아키텍처 설계
- 확장성 고려사항
- 모니터링 및 로깅
- A/B 테스팅

**실행**:
```bash
python step6_full_integration.py
```

---

## 🛠️ 환경 설정

### 필수 패키지 설치

```bash
# 기본 LangChain
pip install langchain langchain-openai langchain-community

# LangGraph (Agentic RAG)
pip install langgraph

# 벡터 스토어 및 검색
pip install faiss-cpu sentence-transformers

# GraphRAG
pip install networkx

# 리랭킹
pip install flashrank

# 문서 처리
pip install pypdf pillow

# 유틸리티
pip install python-dotenv pydantic
```

### 환경 변수 설정

`.env` 파일:
```env
OPENAI_API_KEY=your-openai-api-key-here
```

---

## 📊 학습 전략

### 추천 학습 순서

1. **기초 탄탄히** (Step 1-2)
   - 벡터 검색의 기본 원리 이해
   - 실제로 코드 실행하며 파라미터 조정 경험

2. **개념 확장** (Step 3-4)
   - GraphRAG의 차별점 이해
   - 하이브리드 검색의 시너지 효과 체감

3. **실전 적용** (Step 5-6)
   - Agentic RAG로 자동화
   - 프로덕션 배포 고려사항 학습

### 실습 팁

- **코드 수정**: 파라미터를 바꿔가며 결과 변화 관찰
- **디버깅**: `verbose=True`로 내부 동작 확인
- **비교**: 각 단계의 성능 차이 측정
- **질문**: 각 단계마다 "왜?"라고 질문하기

---

## 🎓 핵심 개념 요약

### 1. RAG의 진화

```
기본 RAG (Naive RAG)
  ↓
Advanced RAG (리랭킹, 하이브리드)
  ↓
Modular RAG (GraphRAG, 멀티모달)
  ↓
Agentic RAG (자율 의사결정)
```

### 2. 검색 전략 비교

| 전략 | 장점 | 단점 | 사용 시기 |
|------|------|------|-----------|
| Vector | 의미적 유사성 우수 | 구조 정보 부족 | 일반적 QA |
| Graph | 관계 탐색 강력 | 초기 구축 비용 높음 | 지식 기반 추론 |
| Hybrid | 두 장점 결합 | 복잡도 증가 | 복합 쿼리 |

### 3. Agentic RAG 의사결정 흐름

```
사용자 질의
  ↓
[라우팅] Vector / Graph / Hybrid?
  ↓
[검색] 문서 검색
  ↓
[평가] 문서 관련성?
  ↓
Yes → [생성] 답변 생성
No → [재작성] 쿼리 개선 → 다시 검색
```

---

## 📈 성능 벤치마크 (예시)

| 시스템 | Precision@5 | Recall@5 | 응답시간 |
|--------|-------------|----------|----------|
| Basic RAG | 0.65 | 0.58 | 1.2s |
| + Reranking | 0.78 | 0.62 | 1.8s |
| + GraphRAG | 0.82 | 0.71 | 2.5s |
| Agentic RAG | 0.89 | 0.76 | 3.1s |

*실제 수치는 데이터셋과 도메인에 따라 달라집니다*

---

## 🚀 다음 단계

### 프로덕션 배포

1. **벡터 DB 업그레이드**: FAISS → Pinecone/Qdrant
2. **그래프 DB**: NetworkX → Neo4j
3. **모니터링**: LangSmith 통합
4. **평가**: Ragas 프레임워크 사용
5. **최적화**: 캐싱, 배치 처리

### 확장 방향

- **멀티모달**: GPT-4V로 이미지 분석
- **에이전트 도구**: 웹 검색, 계산기 추가
- **대화 메모리**: 컨텍스트 유지
- **스트리밍**: 점진적 답변 생성

---

## 📖 참고 자료

- [LangChain 공식 문서](https://python.langchain.com/)
- [LangGraph 가이드](https://langchain-ai.github.io/langgraph/)
- [Microsoft GraphRAG 논문](https://arxiv.org/abs/2404.16130)
- [Advanced RAG 기법](https://github.com/langchain-ai/rag-from-scratch)

---

## 💡 학습 체크리스트

- [ ] Step 1: 문서 로딩 및 벡터 인덱스 구축
- [ ] Step 2: 벡터 검색과 리랭킹 이해
- [ ] Step 3: GraphRAG 개념과 구현
- [ ] Step 4: 하이브리드 검색 전략
- [ ] Step 5: LangGraph로 Agentic RAG 구현
- [ ] Step 6: 전체 시스템 통합 및 최적화
- [ ] 실제 데이터로 실습
- [ ] 프로덕션 배포 계획 수립

Happy Learning! 🎉
