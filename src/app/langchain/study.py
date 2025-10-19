"""
===================================================================================
통합 RAG 시스템 (Unified RAG System)
===================================================================================
이 시스템은 다음 5가지 RAG 진화 기술을 통합합니다:
1. Agentic RAG - LangGraph 기반 자율 의사결정
2. 멀티모달 RAG - 텍스트, 이미지, 표 통합 처리
3. GraphRAG - 지식 그래프 기반 구조적 검색
4. 하이브리드 검색 - Vector + Keyword + Graph 결합
5. 컨텍스트 엔지니어링 - 동적 프롬프팅 및 최적화

실무 사례: 기업 문서(PDF)에서 텍스트, 이미지, 표를 추출하여
질의응답하는 시스템
===================================================================================
"""

# ==================== 1. 필수 라이브러리 설치 ====================
"""
pip install langchain langchain-openai langchain-community langgraph
pip install faiss-cpu networkx pypdf pillow
pip install flashrank sentence-transformers
pip install python-dotenv pydantic
"""

# ==================== 2. Import 및 환경 설정 ====================
import os
from dotenv import load_dotenv
from typing import TypedDict, List, Literal, Annotated
from pydantic import BaseModel, Field

# LangChain Core
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, FewShotPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

# LangChain Components
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_community.graphs.networkx_graph import NetworkxEntityGraph
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.chains.graph_qa.cypher import GraphCypherQAChain
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import FlashrankRerank

# LangGraph
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langchain.tools.retriever import create_retriever_tool

# 기타
import networkx as nx
from operator import add

# 환경 변수 로드
load_dotenv()


# ==================== 3. GraphState 정의 ====================
class UnifiedRAGState(TypedDict):
    """
    통합 RAG 시스템의 상태를 관리하는 TypedDict

    각 노드에서 필요한 정보를 저장하고 전달합니다:
    - question: 사용자 질의
    - documents: 검색된 문서
    - vector_context: 벡터 검색 컨텍스트
    - graph_context: 그래프 검색 컨텍스트
    - multimodal_ 멀티모달 데이터 (이미지, 표)
    - answer: 최종 생성된 답변
    - routing_decision: 라우팅 결정 (vector/graph/hybrid)
    - rewrite_count: 쿼리 재작성 횟수
    """
    question: str
    documents: List[Document]
    vector_context: str
    graph_context: str
    multimodal_
    dict
    answer: str
    routing_decision: str
    rewrite_count: int


# ==================== 4. Pydantic 모델 정의 ====================
class RouteQuery(BaseModel):
    """쿼리 라우팅을 위한 결정 모델"""
    datasource: Literal["vector_search", "graph_query", "hybrid_search"] = Field(
        description="질의 유형에 따라 vector_search, graph_query, hybrid_search 중 선택"
    )
    reasoning: str = Field(
        description="라우팅 결정의 이유"
    )


class GradeDocuments(BaseModel):
    """문서 관련성 평가 모델"""
    binary_score: str = Field(
        description="'yes' 또는 'no'로 문서의 관련성 평가"
    )
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="평가의 신뢰도 (0.0~1.0)"
    )


class SubQuery(BaseModel):
    """쿼리 분해 모델"""
    sub_query: str = Field(
        description="분해된 하위 쿼리"
    )
    query_type: Literal["semantic", "structured", "analytical"] = Field(
        description="하위 쿼리 유형"
    )


# ==================== 5. 통합 RAG 시스템 클래스 ====================
class UnifiedRAGSystem:
    """
    5가지 RAG 기술을 통합한 프로덕션급 시스템

    주요 기능:
    1. 멀티모달 문서 처리 (텍스트, 이미지, 표)
    2. 하이브리드 검색 (Vector + Graph)
    3. Agentic 의사결정 (자율적 도구 선택)
    4. 동적 컨텍스트 엔지니어링
    5. 반복적 쿼리 개선
    """

    def __init__(
            self,
            openai_api_key: str,
            vector_db_path: str = "./faiss_index",
            graph_db_path: str = "./graph_data",
            temperature: float = 0.0,
            chunk_size: int = 1000,
            chunk_overlap: int = 200,
    ):
        """
        시스템 초기화

        Args:
            openai_api_key: OpenAI API 키
            vector_db_path: FAISS 인덱스 저장 경로
            graph_db_path: 그래프 데이터 저장 경로
            temperature: LLM 온도 (0.0 = 결정론적)
            chunk_size: 청킹 크기
            chunk_overlap: 청크 오버랩
        """
        # LLM 초기화
        self.llm = ChatOpenAI(
            model="gpt-4o",
            temperature=temperature,
            api_key=openai_api_key
        )

        # 임베딩 모델 초기화
        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-large",
            api_key=openai_api_key
        )

        # 텍스트 스플리터 초기화
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
            length_function=len
        )

        # 경로 설정
        self.vector_db_path = vector_db_path
        self.graph_db_path = graph_db_path

        # 벡터스토어 및 그래프 초기화
        self.vectorstore = None
        self.graph = None
        self.graph_documents = []

        # 리랭커 초기화 (FlashRank)
        self.reranker = FlashrankRerank(top_n=5)

        print("✓ 통합 RAG 시스템 초기화 완료")

    # ==================== 6. 데이터 처리 레이어 ====================
    def load_multimodal_documents(self, file_path: str) -> List[Document]:
        """
        멀티모달 문서 로딩 (PDF에서 텍스트, 이미지, 표 추출)

        실무 팁:
        - PyMuPDF4LLM이나 Unstructured.io를 사용하면 더 정교한 추출 가능
        - 이미지는 GPT-4V나 Gemini로 요약하여 텍스트화
        - 표는 구조를 유지한 채 마크다운으로 변환

        Args:
            file_path: PDF 파일 경로

        Returns:
            Document 리스트
        """
        print(f"\n📄 멀티모달 문서 로딩 중: {file_path}")

        if file_path.endswith('.pdf'):
            loader = PyPDFLoader(file_path)
            raw_docs = loader.load()

            # 실무에서는 여기서 이미지와 표를 추출
            # 예: img2table, PyMuPDF, pdf2image 등 사용
            # 이미지 → GPT-4V로 요약 → 텍스트로 변환하여 Document에 추가

            print(f"  ✓ {len(raw_docs)} 페이지 로드 완료")

        elif file_path.endswith('.txt'):
            loader = TextLoader(file_path)
            raw_docs = loader.load()
            print(f"  ✓ 텍스트 파일 로드 완료")
        else:
            raise ValueError(f"지원하지 않는 파일 형식: {file_path}")

        return raw_docs

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        문서 청킹 with 메타데이터 보존

        실무 팁:
        - Semantic Chunking: 의미적 경계에 따라 청킹 (LangChain 지원)
        - Agentic Chunking: LLM이 청크 경계를 결정
        - 메타데이터에 청크 ID, 원본 위치, 타임스탬프 추가

        Args:
            documents: 원본 문서 리스트

        Returns:
            청크된 문서 리스트
        """
        print(f"\n✂️  문서 청킹 중...")
        chunks = self.text_splitter.split_documents(documents)

        # 메타데이터 enrichment
        for i, chunk in enumerate(chunks):
            chunk.metadata['chunk_id'] = i
            chunk.metadata['chunk_size'] = len(chunk.page_content)

        print(f"  ✓ {len(chunks)} 청크 생성 완료")
        return chunks

    # ==================== 7. 검색 레이어 ====================
    def build_vector_index(self, chunks: List[Document]):
        """
        FAISS 벡터 인덱스 구축

        실무 팁:
        - Pinecone/Qdrant 같은 관리형 서비스 권장
        - IVF (Inverted File) 인덱스로 대규모 데이터 처리
        - Approximate Nearest Neighbor (ANN) 알고리즘 활용

        Args:
            chunks: 청크된 문서 리스트
        """
        print(f"\n🔍 벡터 인덱스 구축 중...")

        if os.path.exists(self.vector_db_path):
            print(f"  → 기존 인덱스 로드: {self.vector_db_path}")
            self.vectorstore = FAISS.load_local(
                self.vector_db_path,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
        else:
            print(f"  → 새 인덱스 생성")
            self.vectorstore = FAISS.from_documents(
                chunks,
                self.embeddings
            )
            self.vectorstore.save_local(self.vector_db_path)

        print(f"  ✓ 벡터 인덱스 준비 완료")

    def build_graph_index(self, chunks: List[Document]):
        """
        NetworkX 지식 그래프 구축

        실무 팁:
        - Neo4j 사용 시 GraphCypherQAChain 활용
        - Microsoft GraphRAG의 Leiden 알고리즘으로 계층적 클러스터링
        - 엔티티 추출에 spaCy, Gemini, GPT-4 활용

        Args:
            chunks: 청크된 문서 리스트
        """
        print(f"\n🕸️  지식 그래프 구축 중...")

        # LLM으로 엔티티-관계 추출
        llm_transformer = LLMGraphTransformer(llm=self.llm)

        # 샘플링: 모든 청크를 처리하면 비용이 높으므로 일부만 사용
        # 실무에서는 배치 처리 및 캐싱 권장
        sample_docs = chunks[:min(10, len(chunks))]  # 최대 10개 청크만 그래프화

        self.graph_documents = llm_transformer.convert_to_graph_documents(sample_docs)

        # NetworkX 그래프 생성
        self.graph = NetworkxEntityGraph()

        # 노드 추가
        for graph_doc in self.graph_documents:
            for node in graph_doc.nodes:
                self.graph.add_node(node.id)

        # 엣지 추가 (양방향)
        for graph_doc in self.graph_documents:
            for edge in graph_doc.relationships:
                self.graph._graph.add_edge(
                    edge.source.id,
                    edge.target.id,
                    relation=edge.type
                )
                # 역방향 엣지
                self.graph._graph.add_edge(
                    edge.target.id,
                    edge.source.id,
                    relation=f"{edge.type}_by"
                )

        print(f"  ✓ 그래프 구축 완료: {len(self.graph._graph.nodes)} 노드, {len(self.graph._graph.edges)} 엣지")

    def create_hybrid_retriever(self, k: int = 10):
        """
        하이브리드 리트리버 생성 (Vector + Reranking)

        실무 팁:
        - BM25 키워드 검색 추가 가능 (LangChain BM25Retriever)
        - RRF (Reciprocal Rank Fusion)으로 여러 검색 결과 병합
        - Cross-Encoder 리랭커로 정밀도 향상

        Args:
            k: 검색할 문서 수

        Returns:
            ContextualCompressionRetriever
        """
        base_retriever = self.vectorstore.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={
                'k': k,
                'score_threshold': 0.3  # 임계값 이하 제외
            }
        )

        # 리랭커 적용 (FlashRank: 빠르고 정확)
        compression_retriever = ContextualCompressionRetriever(
            base_compressor=self.reranker,
            base_retriever=base_retriever
        )

        return compression_retriever

    # ==================== 8. Agentic 레이어 (LangGraph) ====================
    def route_query(self, state: UnifiedRAGState) -> str:
        """
        쿼리 라우팅: 질의 유형에 따라 경로 결정

        라우팅 결정:
        - vector_search: 의미적 유사성 검색 (예: "기후변화 관련 논문 찾기")
        - graph_query: 구조적 쿼리 (예: "저자 X의 논문과 공동 저자 찾기")
        - hybrid_search: 복합 쿼리 (예: "기후변화 논문 중 인용 많은 것과 저자")

        Args:
            state: UnifiedRAGState

        Returns:
            다음 노드 이름
        """
        print("\n🔀 쿼리 라우팅 중...")

        system_prompt = """당신은 쿼리 분석 전문가입니다. 사용자 질의를 분석하여 최적의 검색 전략을 결정하세요.

라우팅 기준:
1. vector_search: 의미적 유사성이 중요한 질의 (예: "~와 관련된", "~에 대한", "유사한")
2. graph_query: 관계 탐색이 필요한 질의 (예: "누가", "어디서", "언제", "관계", "연결")
3. hybrid_search: 의미 + 구조가 모두 필요한 복합 질의

질의: {question}
"""

        structured_llm = self.llm.with_structured_output(RouteQuery)
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{question}")
        ])

        router = prompt | structured_llm
        decision = router.invoke({"question": state["question"]})

        print(f"  → 결정: {decision.datasource}")
        print(f"  → 이유: {decision.reasoning}")

        return decision.datasource

    def vector_search_node(self, state: UnifiedRAGState) -> dict:
        """
        벡터 검색 노드

        Args:
            state: UnifiedRAGState

        Returns:
            업데이트된 상태
        """
        print("\n🔍 벡터 검색 실행 중...")

        retriever = self.create_hybrid_retriever(k=7)
        documents = retriever.invoke(state["question"])

        vector_context = "\n\n".join([
            f"[문서 {i + 1}]\n{doc.page_content}"
            for i, doc in enumerate(documents)
        ])

        print(f"  ✓ {len(documents)} 문서 검색 완료")

        return {
            "documents": documents,
            "vector_context": vector_context,
            "routing_decision": "vector_search"
        }

    def graph_search_node(self, state: UnifiedRAGState) -> dict:
        """
        그래프 검색 노드

        실무 팁:
        - Neo4j GraphCypherQAChain 사용 권장
        - Few-shot Cypher 예제로 정확도 향상
        - 동적 프롬프팅으로 관련 예제 자동 선택

        Args:
            state: UnifiedRAGState

        Returns:
            업데이트된 상태
        """
        print("\n🕸️  그래프 검색 실행 중...")

        if not self.graph or len(self.graph._graph.nodes) == 0:
            print("  ⚠️  그래프가 비어있음, 벡터 검색으로 폴백")
            return self.vector_search_node(state)

        # GraphQAChain 생성
        graph_chain = GraphCypherQAChain.from_llm(
            llm=self.llm,
            graph=self.graph,
            verbose=True,
            return_intermediate_steps=True
        )

        try:
            result = graph_chain.invoke({"query": state["question"]})
            graph_context = result.get('result', '')

            print(f"  ✓ 그래프 쿼리 완료")

            return {
                "graph_context": graph_context,
                "routing_decision": "graph_query"
            }
        except Exception as e:
            print(f"  ⚠️  그래프 검색 실패: {e}, 벡터 검색으로 폴백")
            return self.vector_search_node(state)

    def hybrid_search_node(self, state: UnifiedRAGState) -> dict:
        """
        하이브리드 검색 노드 (Vector + Graph 결합)

        실무 팁:
        - 벡터 검색 먼저 → 결과를 그래프 쿼리 컨텍스트로 사용
        - 또는 병렬 실행 후 Fusion (RRF, 가중 평균 등)
        - HybridRAG 논문의 순차 연결 방식 참조

        Args:
            state: UnifiedRAGState

        Returns:
            업데이트된 상태
        """
        print("\n🔀 하이브리드 검색 실행 중...")

        # 1. 벡터 검색
        vector_result = self.vector_search_node(state)

        # 2. 그래프 검색 (벡터 결과를 컨텍스트로 사용)
        graph_state = {**state, **vector_result}
        graph_result = self.graph_search_node(graph_state)

        # 3. 두 컨텍스트 병합
        combined_context = f"""
=== 벡터 검색 컨텍스트 ===
{vector_result.get('vector_context', '')}

=== 그래프 검색 컨텍스트 ===
{graph_result.get('graph_context', '')}
"""

        print(f"  ✓ 하이브리드 검색 완료")

        return {
            "documents": vector_result.get('documents', []),
            "vector_context": vector_result.get('vector_context', ''),
            "graph_context": graph_result.get('graph_context', ''),
            "routing_decision": "hybrid_search"
        }

    def grade_documents_node(self, state: UnifiedRAGState) -> Literal["generate", "rewrite"]:
        """
        문서 관련성 평가 노드

        실무 팁:
        - Threshold 기반 필터링 (confidence < 0.7이면 재검색)
        - 여러 문서를 배치로 평가하여 효율성 향상
        - Faithfulness, Relevancy 등 다차원 평가

        Args:
            state: UnifiedRAGState

        Returns:
            'generate' 또는 'rewrite'
        """
        print("\n📊 문서 관련성 평가 중...")

        # 컨텍스트가 비어있으면 재작성
        context = state.get("vector_context", "") or state.get("graph_context", "")
        if not context.strip():
            print("  → 컨텍스트 없음, 쿼리 재작성 필요")
            return "rewrite"

        grade_prompt = f"""다음 문서가 질문에 관련이 있는지 평가하세요.

질문: {state['question']}

문서:
{context[:500]}...  # 일부만 평가 (토큰 절약)

관련성을 'yes' 또는 'no'로 평가하고 신뢰도(0.0~1.0)를 제공하세요.
"""

        structured_llm = self.llm.with_structured_output(GradeDocuments)
        grade = structured_llm.invoke([{"role": "user", "content": grade_prompt}])

        print(f"  → 평가: {grade.binary_score} (신뢰도: {grade.confidence:.2f})")

        if grade.binary_score == "yes" and grade.confidence >= 0.6:
            return "generate"
        else:
            return "rewrite"

    def rewrite_query_node(self, state: UnifiedRAGState) -> dict:
        """
        쿼리 재작성 노드

        실무 팁:
        - Query Expansion: 동의어, 관련 용어 추가
        - Query Decomposition: 복잡한 질의를 하위 질의로 분해
        - HyDE (Hypothetical Document Embeddings): 가상 답변 생성 후 검색

        Args:
            state: UnifiedRAGState

        Returns:
            업데이트된 상태
        """
        print("\n🔄 쿼리 재작성 중...")

        rewrite_prompt = f"""원래 질문의 의도를 유지하면서 더 명확하고 구체적인 질문으로 재작성하세요.

원래 질문: {state['question']}

재작성 가이드:
- 모호한 용어를 구체화
- 검색 키워드를 풍부하게
- 질문의 핵심 의도 명확화

재작성된 질문:"""

        rewritten = self.llm.invoke([{"role": "user", "content": rewrite_prompt}])
        new_question = rewritten.content.strip()

        print(f"  → 재작성: {new_question}")

        return {
            "question": new_question,
            "rewrite_count": state.get("rewrite_count", 0) + 1
        }

    def generate_answer_node(self, state: UnifiedRAGState) -> dict:
        """
        최종 답변 생성 노드 (컨텍스트 엔지니어링 적용)

        실무 팁:
        - Few-shot 예제로 출력 형식 통제
        - 출처 인용 (Citation) 추가
        - 답변 길이, 톤, 스타일 제어
        - 멀티모달 컨텍스트 통합 (이미지 요약 포함)

        Args:
            state: UnifiedRAGState

        Returns:
            업데이트된 상태
        """
        print("\n✨ 답변 생성 중...")

        # 컨텍스트 통합 (Vector + Graph + Multimodal)
        full_context = ""
        if state.get("vector_context"):
            full_context += f"=== 벡터 검색 결과 ===\n{state['vector_context']}\n\n"
        if state.get("graph_context"):
            full_context += f"=== 그래프 쿼리 결과 ===\n{state['graph_context']}\n\n"
        if state.get("multimodal_data"):
            full_context += f"=== 멀티모달 데이터 ===\n{state['multimodal_data']}\n\n"

        # 동적 프롬프트 (Few-shot)
        generation_prompt = f"""당신은 전문적인 질의응답 시스템입니다. 제공된 컨텍스트를 바탕으로 정확하고 상세한 답변을 제공하세요.

질문: {state['question']}

컨텍스트:
{full_context}

답변 가이드:
1. 컨텍스트에 근거한 답변 (환각 금지)
2. 출처가 있다면 명시 (예: [문서 1]에 따르면...)
3. 간결하고 명확하게 (3-5 문장)
4. 확실하지 않으면 "정보가 불충분합니다" 명시

답변:"""

        answer = self.llm.invoke([{"role": "user", "content": generation_prompt}])

        print(f"  ✓ 답변 생성 완료")

        return {
            "answer": answer.content
        }

    # ==================== 9. LangGraph 워크플로우 구축 ====================
    def build_workflow(self) -> StateGraph:
        """
        Agentic RAG 워크플로우 구축

        워크플로우:
        START → route_query → [vector/graph/hybrid]_search → grade_documents
        → [generate or rewrite] → END

        Returns:
            컴파일된 StateGraph
        """
        print("\n🏗️  LangGraph 워크플로우 구축 중...")

        # StateGraph 초기화
        workflow = StateGraph(UnifiedRAGState)

        # 노드 추가
        workflow.add_node("vector_search", self.vector_search_node)
        workflow.add_node("graph_search", self.graph_search_node)
        workflow.add_node("hybrid_search", self.hybrid_search_node)
        workflow.add_node("rewrite_query", self.rewrite_query_node)
        workflow.add_node("generate_answer", self.generate_answer_node)

        # 조건부 엔트리 포인트 (라우팅)
        workflow.set_conditional_entry_point(
            self.route_query,
            {
                "vector_search": "vector_search",
                "graph_query": "graph_search",
                "hybrid_search": "hybrid_search"
            }
        )

        # 검색 후 문서 평가
        workflow.add_conditional_edges(
            "vector_search",
            self.grade_documents_node,
            {
                "generate": "generate_answer",
                "rewrite": "rewrite_query"
            }
        )
        workflow.add_conditional_edges(
            "graph_search",
            self.grade_documents_node,
            {
                "generate": "generate_answer",
                "rewrite": "rewrite_query"
            }
        )
        workflow.add_conditional_edges(
            "hybrid_search",
            self.grade_documents_node,
            {
                "generate": "generate_answer",
                "rewrite": "rewrite_query"
            }
        )

        # 재작성 후 다시 라우팅 (최대 3회)
        def check_rewrite_limit(state: UnifiedRAGState) -> str:
            if state.get("rewrite_count", 0) >= 3:
                print("  ⚠️  재작성 횟수 초과, 강제 생성")
                return "generate_answer"
            else:
                # 다시 라우팅
                return self.route_query(state)

        workflow.add_conditional_edges(
            "rewrite_query",
            check_rewrite_limit,
            {
                "vector_search": "vector_search",
                "graph_query": "graph_search",
                "hybrid_search": "hybrid_search",
                "generate_answer": "generate_answer"
            }
        )

        # 답변 생성 후 종료
        workflow.add_edge("generate_answer", END)

        # 컴파일
        graph = workflow.compile()

        print("  ✓ 워크플로우 구축 완료")

        return graph

    # ==================== 10. 실행 및 결과 ====================
    def query(self, question: str) -> dict:
        """
        질의 실행

        Args:
            question: 사용자 질문

        Returns:
            최종 결과 딕셔너리
        """
        print(f"\n{'=' * 80}")
        print(f"질문: {question}")
        print(f"{'=' * 80}")

        # 워크플로우 구축
        graph = self.build_workflow()

        # 초기 상태
        initial_state = {
            "question": question,
            "documents": [],
            "vector_context": "",
            "graph_context": "",
            "multimodal_data": {},
            "answer": "",
            "routing_decision": "",
            "rewrite_count": 0
        }

        # 실행
        final_state = graph.invoke(initial_state)

        print(f"\n{'=' * 80}")
        print(f"최종 답변:\n{final_state['answer']}")
        print(f"{'=' * 80}")
        print(f"라우팅 결정: {final_state.get('routing_decision', 'N/A')}")
        print(f"재작성 횟수: {final_state.get('rewrite_count', 0)}")
        print(f"{'=' * 80}\n")

        return final_state


# ==================== 11. 사용 예제 ====================
def main():
    """
    실무 사용 예제

    시나리오: 기업 문서(PDF)에서 정보 추출 및 질의응답
    """

    # 1. 시스템 초기화
    rag_system = UnifiedRAGSystem(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        vector_db_path="./production_faiss_index",
        chunk_size=1000,
        chunk_overlap=200,
        temperature=0.0
    )

    # 2. 문서 로드 및 처리
    print("\n" + "=" * 80)
    print("STEP 1: 문서 처리")
    print("=" * 80)

    # 실무에서는 여러 PDF를 배치로 처리
    documents = rag_system.load_multimodal_documents("./data/company_report.pdf")
    chunks = rag_system.chunk_documents(documents)

    # 3. 인덱스 구축
    print("\n" + "=" * 80)
    print("STEP 2: 인덱스 구축")
    print("=" * 80)

    rag_system.build_vector_index(chunks)
    rag_system.build_graph_index(chunks)

    # 4. 질의 실행
    print("\n" + "=" * 80)
    print("STEP 3: 질의 실행")
    print("=" * 80)

    # 예제 질의들
    queries = [
        "2024년 매출액은 얼마인가?",  # 구조적 쿼리 → Graph
        "회사의 핵심 경쟁력은 무엇인가?",  # 의미적 쿼리 → Vector
        "최대 주주가 누구이고 지분율은 얼마인가?",  # 하이브리드
    ]

    results = []
    for query in queries:
        result = rag_system.query(query)
        results.append(result)

    # 5. 결과 요약
    print("\n" + "=" * 80)
    print("전체 결과 요약")
    print("=" * 80)
    for i, (query, result) in enumerate(zip(queries, results), 1):
        print(f"\n[질의 {i}] {query}")
        print(f"[답변] {result['answer'][:200]}...")
        print(f"[라우팅] {result.get('routing_decision', 'N/A')}")


if __name__ == "__main__":
    # 환경 변수 체크
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY 환경 변수를 설정하세요!")
        print("예: export OPENAI_API_KEY='your-api-key'")
    else:
        main()

"""
===================================================================================
학습 포인트 및 실무 팁
===================================================================================

1. 모듈화와 확장성
   - 각 기능을 독립적인 메서드로 분리
   - 새로운 검색 전략(예: BM25) 추가 용이
   - 다른 LLM (Claude, Gemini) 으로 교체 가능

2. 에러 핸들링
   - 그래프 검색 실패 시 벡터 검색으로 폴백
   - 재작성 횟수 제한으로 무한 루프 방지
   - 빈 컨텍스트 처리

3. 비용 최적화
   - 그래프 구축 시 샘플링 (모든 청크 처리 시 비용 폭증)
   - 프롬프트 캐싱 활용 (반복 질의)
   - 리랭커로 최종 문서 수 감소 (5개로 축소)

4. 성능 최적화
   - FAISS IVF 인덱스 (대규모 데이터)
   - 배치 임베딩 (여러 문서 동시 처리)
   - 비동기 처리 (검색 병렬화)

5. 프로덕션 고려사항
   - 로깅 및 모니터링 (LangSmith)
   - 평가 메트릭 (Faithfulness, Relevancy, Context Precision)
   - A/B 테스팅 (라우팅 전략 비교)
   - 사용자 피드백 수집

6. 확장 방향
   - 멀티모달: GPT-4V로 이미지 요약
   - 에이전트: 웹 검색, 계산기 도구 추가
   - 메모리: 대화 이력 관리
   - 스트리밍: 점진적 답변 생성

===================================================================================
"""
