# LangChain 학습 예제

이 디렉토리는 LangChain을 단계별로 학습하기 위한 예제 코드를 포함합니다.

## 학습 순서

### 1. 기본 (01_basic/)
LangChain의 기본 개념과 간단한 LLM 호출
- `simple_chat.py`: 기본 LLM 채팅
- `prompt_template.py`: 프롬프트 템플릿 사용
- `output_parser.py`: 출력 파서

### 2. 체인 (02_chains/)
LangChain의 체인 구성 방법
- `sequential_chain.py`: 순차 체인
- `lcel_chain.py`: LCEL(LangChain Expression Language)
- `custom_chain.py`: 커스텀 체인

### 3. RAG (03_rag/)
RAG(Retrieval-Augmented Generation) 구현
- `basic_rag.py`: 기본 RAG 구현
- `vectorstore_example.py`: 벡터 스토어 사용
- `advanced_rag.py`: 고급 RAG 기능

### 4. 고급 (04_advanced/)
고급 LangChain 기능
- `agents.py`: 에이전트 시스템
- `memory.py`: 대화 기억
- `streaming.py`: 스트리밍 응답

## 실행 방법

```bash
# 가상환경 활성화
source .venv/bin/activate

# 예제 실행
python examples/01_basic/simple_chat.py
```

## 요구사항

- Python 3.13+
- OpenAI API Key (`.env` 파일에 설정)
- 필요한 패키지 설치: `pip install -r requirements.txt`
