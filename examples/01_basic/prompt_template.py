"""
프롬프트 템플릿 예제

LangChain의 프롬프트 템플릿을 사용한 동적 프롬프트 생성
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser

# 환경 변수 로드
load_dotenv()


def basic_template_example():
    """기본 프롬프트 템플릿 예제"""
    print("=== 기본 프롬프트 템플릿 ===\n")

    # LLM 초기화
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    # 프롬프트 템플릿 생성
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "당신은 {subject} 전문가입니다."),
            ("human", "{question}"),
        ]
    )

    # 체인 구성 (LCEL 사용)
    chain = prompt | llm | StrOutputParser()

    # 실행
    response = chain.invoke(
        {
            "subject": "Python 프로그래밍",
            "question": "FastAPI와 Flask의 차이점을 설명해주세요.",
        }
    )

    print(f"질문: FastAPI와 Flask의 차이점을 설명해주세요.\n")
    print(f"답변:\n{response}\n")


def template_with_variables():
    """다양한 변수를 사용한 템플릿"""
    print("=== 변수를 활용한 프롬프트 템플릿 ===\n")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    # 복잡한 프롬프트 템플릿
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "당신은 {role}입니다. {tone} 말투로 답변해주세요.",
            ),
            ("human", "{task}: {content}"),
        ]
    )

    chain = prompt | llm | StrOutputParser()

    # 다양한 역할과 톤으로 실행
    scenarios = [
        {
            "role": "친절한 선생님",
            "tone": "부드럽고 친절한",
            "task": "설명해주세요",
            "content": "Python의 데코레이터가 무엇인가요?",
        },
        {
            "role": "숙련된 개발자",
            "tone": "간결하고 기술적인",
            "task": "리뷰해주세요",
            "content": "이 코드의 성능 이슈를 찾아주세요: for i in range(len(list)): print(list[i])",
        },
    ]

    for scenario in scenarios:
        print(f"역할: {scenario['role']}")
        print(f"질문: {scenario['content']}\n")

        response = chain.invoke(scenario)
        print(f"답변:\n{response}\n")
        print("-" * 80 + "\n")


def main():
    """메인 함수"""
    basic_template_example()
    template_with_variables()


if __name__ == "__main__":
    main()
