# Agentic RAG 워크플로우 다이어그램

## 전체 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────────────┐
│                        사용자 질의 (User Query)                       │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    STEP 1: 쿼리 라우팅 (Query Routing)                │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  LLM 기반 의사결정:                                         │      │
│  │  - 의미적 유사성 필요? → Vector Search                       │      │
│  │  - 관계 탐색 필요? → Graph Query                            │      │
│  │  - 복합 질의? → Hybrid Search                              │      │
│  └──────────────────────────────────────────────────────────┘      │
└────────────┬────────────────┬────────────────┬───────────────────────┘
             │                │                │
             ▼                ▼                ▼
    ┌────────────┐   ┌────────────┐   ┌────────────────┐
    │   Vector   │   │   Graph    │   │    Hybrid      │
    │   Search   │   │   Query    │   │    Search      │
    └─────┬──────┘   └─────┬──────┘   └───────┬────────┘
          │                │                   │
          │                │                   │
          └────────────────┼───────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│              STEP 2: 문서 검색 (Document Retrieval)                   │
│                                                                       │
│  Vector Search Path:                                                 │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  1. 임베딩 변환: Query → Vector                             │      │
│  │  2. FAISS 유사도 검색: Top-K 문서 검색                        │      │
│  │  3. Reranking: FlashRank로 재정렬                           │      │
│  └──────────────────────────────────────────────────────────┘      │
│                                                                       │
│  Graph Search Path:                                                  │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  1. 엔티티 추출: Query → Entities                            │      │
│  │  2. 그래프 탐색: BFS/DFS로 관련 노드 탐색                       │      │
│  │  3. 경로 분석: 관계 체인 추출                                  │      │
│  └──────────────────────────────────────────────────────────┘      │
│                                                                       │
│  Hybrid Search Path:                                                 │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  1. 병렬 검색: Vector + Graph 동시 실행                       │      │
│  │  2. Fusion: RRF 알고리즘으로 결과 병합                         │      │
│  │  3. Re-ranking: 통합 재정렬                                   │      │
│  └──────────────────────────────────────────────────────────┘      │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│            STEP 3: 문서 관련성 평가 (Document Grading)                 │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  LLM 평가:                                                  │      │
│  │  - 질문 ↔ 문서 관련성 점수 (0.0 ~ 1.0)                        │      │
│  │  - Threshold: 0.6 이상 → 생성                                │      │
│  │  - Threshold: 0.6 미만 → 재작성                               │      │
│  └──────────────────────────────────────────────────────────┘      │
└────────────┬───────────────────────────┬────────────────────────────┘
             │                           │
             ▼ (관련성 낮음)              ▼ (관련성 높음)
┌─────────────────────────┐   ┌──────────────────────────────────────┐
│  STEP 4: 쿼리 재작성       │   │  STEP 5: 답변 생성                     │
│  (Query Rewriting)        │   │  (Answer Generation)                 │
│                           │   │                                      │
│ ┌───────────────────────┐│   │ ┌──────────────────────────────────┐│
│ │ LLM 기반 재작성:        ││   │ │ 컨텍스트 통합:                    ││
│ │ - 모호한 용어 구체화    ││   │ │ - Vector Context                 ││
│ │ - 키워드 확장           ││   │ │ - Graph Context                  ││
│ │ - 의도 명확화           ││   │ │ - Multimodal Data                ││
│ └───────────────────────┘│   │ └──────────────────────────────────┘│
│                           │   │                                      │
│ 재작성 횟수 < 3?          │   │ ┌──────────────────────────────────┐│
│   Yes → 다시 라우팅       │   │ │ 프롬프트 엔지니어링:              ││
│   No → 강제 생성          │   │ │ - Few-shot 예제                  ││
└───────┬───────────────────┘   │ │ - 출처 인용 요구                  ││
        │                       │ │ - 형식 제어                       ││
        │                       │ └──────────────────────────────────┘│
        │                       │                                      │
        └───────────────────────┤ ┌──────────────────────────────────┐│
                                │ │ LLM 답변 생성                     ││
                                │ └──────────────────────────────────┘│
                                └──────────────┬───────────────────────┘
                                               │
                                               ▼
                                    ┌────────────────────┐
                                    │   최종 답변 반환    │
                                    └────────────────────┘
```

## 상세 노드 설명

### 1. 쿼리 라우팅 노드 (Query Routing Node)

**입력**: 사용자 질의
**출력**: 검색 전략 결정 (vector_search | graph_query | hybrid_search)

```python
def route_query(state: UnifiedRAGState) -> str:
    """
    질의 유형 분석 및 라우팅 결정

    라우팅 기준:
    - "관련된", "유사한", "대한" → vector_search
    - "누가", "어디서", "관계", "연결" → graph_query
    - 두 가지 모두 필요 → hybrid_search
    """
    structured_llm = llm.with_structured_output(RouteQuery)
    decision = structured_llm.invoke({"question": state["question"]})
    return decision.datasource
```

**의사결정 흐름**:
```
질문: "기후변화와 관련된 논문을 찾아줘"
  → 분석: "관련된" → 의미적 유사성 중요
  → 결정: vector_search

질문: "저자 X의 공동 저자를 찾아줘"
  → 분석: "공동 저자" → 관계 탐색 필요
  → 결정: graph_query

질문: "기후변화 논문 중 인용 많은 것과 저자 정보"
  → 분석: 의미 + 구조 모두 필요
  → 결정: hybrid_search
```

---

### 2. 벡터 검색 노드 (Vector Search Node)

**처리 단계**:
```
1. 쿼리 임베딩
   Query String → Embedding Vector (1536 dim)

2. FAISS 유사도 검색
   Cosine Similarity로 Top-K 검색
   similarity_score_threshold = 0.3 (임계값)

3. Reranking
   FlashRank Cross-Encoder로 재정렬
   Top-K (10개) → Top-N (5개)

4. 컨텍스트 생성
   문서 결합 → 프롬프트용 컨텍스트
```

**코드 예시**:
```python
def vector_search_node(state: UnifiedRAGState) -> dict:
    retriever = vectorstore.as_retriever(
        search_type="similarity_score_threshold",
        search_kwargs={'k': 10, 'score_threshold': 0.3}
    )

    # Reranking
    compression_retriever = ContextualCompressionRetriever(
        base_compressor=FlashrankRerank(top_n=5),
        base_retriever=retriever
    )

    documents = compression_retriever.invoke(state["question"])
    return {"documents": documents, "vector_context": ...}
```

---

### 3. 그래프 검색 노드 (Graph Search Node)

**처리 단계**:
```
1. 엔티티 추출
   "저자 X의 논문" → 엔티티: ["저자 X"]

2. 그래프 탐색
   엔티티를 시작점으로 BFS 탐색
   관계: [저술] → [논문] → [인용]

3. 경로 분석
   엔티티 간 최단 경로, 관계 체인 추출

4. 결과 생성
   관련 노드와 관계를 자연어로 변환
```

**코드 예시**:
```python
def graph_search_node(state: UnifiedRAGState) -> dict:
    graph_chain = GraphCypherQAChain.from_llm(
        llm=llm,
        graph=graph,
        verbose=True
    )

    result = graph_chain.invoke({"query": state["question"]})
    return {"graph_context": result['result']}
```

---

### 4. 문서 평가 노드 (Grade Documents Node)

**평가 기준**:
```
평가 항목:
1. 관련성 (Relevancy): 문서가 질문에 답할 수 있는가?
2. 신뢰도 (Confidence): 평가의 확신 정도
3. 충분성 (Sufficiency): 답변을 생성하기에 충분한가?

판단:
- binary_score = "yes" AND confidence >= 0.6
  → generate (답변 생성)

- binary_score = "no" OR confidence < 0.6
  → rewrite (쿼리 재작성)
```

**코드 예시**:
```python
def grade_documents_node(state: UnifiedRAGState) -> Literal["generate", "rewrite"]:
    structured_llm = llm.with_structured_output(GradeDocuments)
    grade = structured_llm.invoke([{"role": "user", "content": grade_prompt}])

    if grade.binary_score == "yes" and grade.confidence >= 0.6:
        return "generate"
    else:
        return "rewrite"
```

---

### 5. 쿼리 재작성 노드 (Rewrite Query Node)

**재작성 전략**:
```
1. Query Expansion (쿼리 확장)
   "기후변화" → "기후변화, 지구온난화, 온실가스"

2. Query Clarification (명확화)
   "그거" → "FastAPI의 비동기 처리 방식"

3. Query Decomposition (분해)
   복잡한 질의 → 하위 질의 여러 개

4. HyDE (Hypothetical Document Embeddings)
   가상 답변 생성 → 가상 답변으로 검색
```

**코드 예시**:
```python
def rewrite_query_node(state: UnifiedRAGState) -> dict:
    rewrite_prompt = f"""
    원래 질문을 더 명확하고 구체적으로 재작성하세요.
    원래 질문: {state['question']}
    """

    rewritten = llm.invoke([{"role": "user", "content": rewrite_prompt}])
    return {
        "question": rewritten.content,
        "rewrite_count": state.get("rewrite_count", 0) + 1
    }
```

---

### 6. 답변 생성 노드 (Generate Answer Node)

**답변 생성 과정**:
```
1. 컨텍스트 통합
   - Vector Search 결과
   - Graph Query 결과
   - Multimodal 데이터 (이미지, 표)

2. 프롬프트 구성
   - System: 역할 정의
   - Context: 통합 컨텍스트
   - Question: 사용자 질문
   - Instructions: 답변 가이드 (출처 인용, 형식 등)

3. LLM 답변 생성
   - Temperature 조정 (0.0 = 일관성, 1.0 = 창의성)
   - Max tokens 제어

4. 후처리
   - 출처 추가
   - 포맷팅
```

---

## 워크플로우 실행 예시

### 예제 1: 벡터 검색 경로

```
질문: "LangChain의 주요 기능은?"

1. [라우팅]
   → "주요 기능" → 의미적 검색 적합
   → 결정: vector_search

2. [벡터 검색]
   → 임베딩 생성
   → FAISS 검색: Top-10
   → Rerank: Top-5
   → 컨텍스트: "LangChain은... Models, Prompts, Chains..."

3. [문서 평가]
   → 관련성: yes, 신뢰도: 0.95
   → 결정: generate

4. [답변 생성]
   → "LangChain의 주요 기능은 다음과 같습니다:
      1. Models...
      2. Prompts...
      [문서 1, 2에 따르면]"
```

### 예제 2: 쿼리 재작성 경로

```
질문: "그거 어떻게 쓰는 거야?"

1. [라우팅]
   → 모호한 질의
   → 결정: vector_search (기본)

2. [벡터 검색]
   → "그거" 임베딩 (의미 없음)
   → 검색 결과: 관련 없는 문서

3. [문서 평가]
   → 관련성: no, 신뢰도: 0.2
   → 결정: rewrite

4. [쿼리 재작성]
   → "그거" → (컨텍스트에서 추론)
   → "FastAPI의 사용 방법은?"

5. [다시 라우팅] → vector_search
   ...
```

---

## State 관리 (UnifiedRAGState)

```python
class UnifiedRAGState(TypedDict):
    # 입력
    question: str              # 사용자 질문

    # 검색 결과
    documents: List[Document]  # 검색된 문서
    vector_context: str        # 벡터 검색 컨텍스트
    graph_context: str         # 그래프 검색 컨텍스트
    multimodal_data: dict      # 멀티모달 데이터

    # 출력
    answer: str                # 최종 답변

    # 메타
    routing_decision: str      # 라우팅 결정
    rewrite_count: int         # 재작성 횟수
```

**State 흐름**:
```
초기 상태 → 라우팅 → 검색 (state 업데이트)
→ 평가 → [재작성 or 생성] → 최종 상태
```

---

## 성능 최적화 포인트

### 1. 병렬 처리
```
하이브리드 검색 시:
  Vector Search ─┐
                 ├─> Fusion → 결과
  Graph Search ──┘
```

### 2. 캐싱
```
- 임베딩 캐싱: 동일 쿼리 재사용
- 검색 결과 캐싱: 최근 검색 결과 저장
- LLM 응답 캐싱: 유사 질의 재사용
```

### 3. 배치 처리
```
여러 문서 동시 임베딩:
  [Doc1, Doc2, ..., DocN] → Batch Embedding
  (N번 API 호출 → 1번 API 호출)
```

---

Happy Learning! 🚀
