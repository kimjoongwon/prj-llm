"""
LCEL (LangChain Expression Language) 체인 예제

LCEL을 사용한 체인 구성 방법
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableParallel

# 환경 변수 로드
load_dotenv()


def basic_lcel_chain():
    """기본 LCEL 체인 예제"""
    print("=== 기본 LCEL 체인 ===\n")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)
    prompt = ChatPromptTemplate.from_template("{topic}에 대해 간단히 설명해주세요.")
    output_parser = StrOutputParser()

    # LCEL을 사용한 체인 구성 (| 연산자 사용)
    chain = prompt | llm | output_parser

    # 실행
    response = chain.invoke({"topic": "RAG (Retrieval-Augmented Generation)"})
    print(f"답변:\n{response}\n")


def sequential_chain():
    """순차적 체인 예제"""
    print("=== 순차적 체인 ===\n")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    # 첫 번째 체인: 주제 생성
    topic_prompt = ChatPromptTemplate.from_template(
        "{domain} 분야의 흥미로운 주제를 하나만 제시해주세요. 주제만 말해주세요."
    )
    topic_chain = topic_prompt | llm | StrOutputParser()

    # 두 번째 체인: 주제 설명
    explanation_prompt = ChatPromptTemplate.from_template(
        "다음 주제에 대해 3줄로 설명해주세요:\n{topic}"
    )
    explanation_chain = explanation_prompt | llm | StrOutputParser()

    # 순차적 체인 구성
    full_chain = {"topic": topic_chain} | explanation_chain

    # 실행
    print("분야: AI/ML\n")
    response = full_chain.invoke({"domain": "AI/ML"})
    print(f"결과:\n{response}\n")


def parallel_chain():
    """병렬 체인 예제"""
    print("=== 병렬 체인 ===\n")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    # 여러 관점에서 분석하는 체인들
    pros_chain = (
        ChatPromptTemplate.from_template("{technology}의 장점 3가지를 나열해주세요.")
        | llm
        | StrOutputParser()
    )

    cons_chain = (
        ChatPromptTemplate.from_template("{technology}의 단점 3가지를 나열해주세요.")
        | llm
        | StrOutputParser()
    )

    use_cases_chain = (
        ChatPromptTemplate.from_template(
            "{technology}의 주요 사용 사례 3가지를 나열해주세요."
        )
        | llm
        | StrOutputParser()
    )

    # 병렬 체인 구성
    parallel_chain = RunnableParallel(
        pros=pros_chain,
        cons=cons_chain,
        use_cases=use_cases_chain,
    )

    # 실행
    technology = "FastAPI"
    print(f"기술: {technology}\n")
    result = parallel_chain.invoke({"technology": technology})

    print("=== 분석 결과 ===")
    print(f"\n[장점]\n{result['pros']}")
    print(f"\n[단점]\n{result['cons']}")
    print(f"\n[사용 사례]\n{result['use_cases']}\n")


def main():
    """메인 함수"""
    basic_lcel_chain()
    print("-" * 80 + "\n")

    sequential_chain()
    print("-" * 80 + "\n")

    parallel_chain()


if __name__ == "__main__":
    main()
