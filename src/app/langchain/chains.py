"""
LangChain chains configuration.

체인 구성 및 관리
"""

import os
from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.documents import Document


def get_llm_model(
    model: str = "gpt-4o-mini", temperature: float = 0.7, **kwargs
) -> ChatOpenAI:
    """
    LLM 모델 인스턴스 생성

    Args:
        model: 사용할 OpenAI 모델명
        temperature: 모델 온도
        **kwargs: 추가 모델 설정

    Returns:
        ChatOpenAI 인스턴스
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")

    return ChatOpenAI(
        model=model,
        temperature=temperature,
        openai_api_key=api_key,
        **kwargs,
    )


def create_chat_chain(temperature: float = 0.7):
    """
    기본 채팅 체인 생성

    Args:
        temperature: 모델 온도

    Returns:
        실행 가능한 체인
    """
    llm = get_llm_model(temperature=temperature)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "You are a helpful assistant."),
            ("human", "{message}"),
        ]
    )

    chain = prompt | llm | StrOutputParser()
    return chain


def create_rag_chain(
    retriever,
    temperature: float = 0.7,
    model: str = "gpt-4o-mini",
):
    """
    RAG 체인 생성

    Args:
        retriever: 문서 검색기
        temperature: 모델 온도
        model: 사용할 모델명

    Returns:
        실행 가능한 RAG 체인
    """
    llm = get_llm_model(model=model, temperature=temperature)

    template = """다음 컨텍스트를 기반으로 질문에 답변하세요. 컨텍스트에 답변이 없으면 모른다고 솔직히 말하세요.

컨텍스트:
{context}

질문: {question}

답변:"""

    prompt = ChatPromptTemplate.from_template(template)

    def format_docs(docs: List[Document]) -> str:
        """문서 리스트를 문자열로 포맷팅"""
        return "\n\n".join(doc.page_content for doc in docs)

    chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain


def create_rag_chain_with_sources(
    retriever,
    temperature: float = 0.7,
    model: str = "gpt-4o-mini",
):
    """
    출처를 포함한 RAG 체인 생성

    Args:
        retriever: 문서 검색기
        temperature: 모델 온도
        model: 사용할 모델명

    Returns:
        답변과 출처를 반환하는 체인
    """
    llm = get_llm_model(model=model, temperature=temperature)

    template = """다음 컨텍스트를 기반으로 질문에 답변하세요. 컨텍스트에 답변이 없으면 모른다고 솔직히 말하세요.

컨텍스트:
{context}

질문: {question}

답변:"""

    prompt = ChatPromptTemplate.from_template(template)

    def format_docs(docs: List[Document]) -> str:
        """문서 리스트를 문자열로 포맷팅"""
        return "\n\n".join(doc.page_content for doc in docs)

    def process_with_sources(inputs: Dict[str, Any]) -> Dict[str, Any]:
        """답변과 출처 문서를 함께 처리"""
        question = inputs["question"]
        docs = retriever.invoke(question)

        # 체인 실행
        answer_chain = (
            {
                "context": lambda x: format_docs(x["docs"]),
                "question": lambda x: x["question"],
            }
            | prompt
            | llm
            | StrOutputParser()
        )

        answer = answer_chain.invoke({"docs": docs, "question": question})

        return {
            "answer": answer,
            "source_documents": docs,
        }

    return process_with_sources
