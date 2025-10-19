"""
기본 LLM 채팅 예제

LangChain을 사용한 가장 간단한 LLM 호출 방법
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# 환경 변수 로드
load_dotenv()


def main():
    """메인 함수"""
    print("=== LangChain 기본 채팅 예제 ===\n")

    # LLM 모델 초기화
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.7,
        openai_api_key=os.getenv("OPENAI_API_KEY"),
    )

    # 메시지 생성
    messages = [
        SystemMessage(content="당신은 친절한 AI 어시스턴트입니다."),
        HumanMessage(content="LangChain이 무엇인지 간단히 설명해주세요."),
    ]

    # LLM 호출
    print("질문: LangChain이 무엇인지 간단히 설명해주세요.\n")
    response = llm.invoke(messages)

    print(f"답변:\n{response.content}\n")

    # 추가 질문
    messages.append(response)
    messages.append(
        HumanMessage(content="LangChain의 주요 구성 요소는 무엇인가요?")
    )

    print("질문: LangChain의 주요 구성 요소는 무엇인가요?\n")
    response = llm.invoke(messages)

    print(f"답변:\n{response.content}\n")


if __name__ == "__main__":
    main()
