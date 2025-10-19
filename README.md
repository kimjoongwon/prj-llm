# Plate API

FastAPI 기반 서버 프로젝트

## 기술 스택

- **Python**: 3.13
- **프레임워크**: FastAPI 0.115.5
- **서버**: Uvicorn
- **설정 관리**: Pydantic Settings
- **AI/ML**: LangChain 0.3.7, OpenAI GPT-4
- **벡터 DB**: ChromaDB 0.5.20

## 프로젝트 구조

```
plate/
├── src/
│   └── app/
│       ├── api/          # API 라우터
│       ├── core/         # 핵심 설정 및 유틸리티
│       ├── models/       # 데이터 모델
│       ├── services/     # 비즈니스 로직
│       └── main.py       # 애플리케이션 진입점
├── tests/                # 테스트 코드
├── config/               # 설정 파일
├── requirements.txt      # Python 의존성
└── pyproject.toml        # 프로젝트 메타데이터
```

## 빠른 시작 (Makefile 사용)

```bash
# 도움말 확인
make help

# 의존성 설치
make install

# 개발 서버 실행 (Hot Reload)
make dev

# 프로덕션 서버 실행
make start
```

## 설치 및 실행

### 1. 가상환경 활성화

```bash
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate  # Windows
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
# 또는
make install
```

### 3. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 편집하여 필요한 설정 수정
```

### 4. 서버 실행

```bash
# 개발 모드 (Hot Reload)
make dev
# 또는
uvicorn src.app.main:app --reload --host 0.0.0.0 --port 8000

# 프로덕션 모드
make start
# 또는
python run.py
```

## API 문서

서버 실행 후 다음 URL에서 자동 생성된 API 문서를 확인할 수 있습니다:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 주요 엔드포인트

### 기본
- `GET /` - 루트 엔드포인트
- `GET /health` - 헬스 체크

### LangChain / RAG
- `POST /langchain/chat` - 기본 LLM 채팅
- `POST /langchain/documents/upload` - 문서 업로드 및 벡터화
- `POST /langchain/rag/query` - RAG 기반 질의응답
- `GET /langchain/documents` - 저장된 문서 목록
- `DELETE /langchain/documents/collection` - 문서 컬렉션 삭제 (개발용)

## Podman (컨테이너)

### Podman 이미지 빌드

```bash
# Makefile 사용 (권장)
make build

# 또는 직접 실행
podman build -t plate-server:latest -f Dockerfile .
```

### Podman 컨테이너 실행

```bash
# Makefile 사용 (권장)
make run

# 또는 직접 실행
podman run -d -p 8000:8000 --name plate-server plate-server:latest

# 환경 변수 전달
podman run -d -p 8000:8000 \
  -e APP_NAME="Plate API" \
  -e DEBUG=True \
  --name plate-server \
  plate-server:latest
```

### 로컬 테스트 (빌드 + 실행 + 헬스체크)

```bash
# 자동화된 테스트
make local-test
```

이 명령어는 다음 작업을 자동으로 수행합니다:
1. 이미지 빌드
2. 컨테이너 실행
3. 헬스체크 엔드포인트 호출
4. 로그 확인
5. 컨테이너 정리

### 수동 테스트

```bash
# 컨테이너 실행
podman run -d -p 8000:8000 --name plate-test plate-server:latest

# 헬스체크
curl http://localhost:8000/health

# 로그 확인
podman logs plate-test

# 컨테이너 중지 및 삭제
podman stop plate-test && podman rm plate-test
# 또는
make stop
```

### Harbor 레지스트리에 푸시

```bash
# Makefile 사용
make push

# 또는 직접 실행
podman tag plate-server:latest harbor.cocdev.co.kr/stg-llm/server:latest
podman push harbor.cocdev.co.kr/stg-llm/server:latest
```

## 개발

### 코드 포맷팅

```bash
make format
# 또는
black src/
```

### 린팅

```bash
make lint
# 또는
ruff check src/
```

### 테스트

```bash
make test
# 또는
pytest
```

### 클린업

```bash
# 빌드 아티팩트 및 캐시 정리
make clean
```

## CI/CD

### Jenkins 배포

프로젝트는 Jenkins를 통해 자동으로 빌드 및 배포됩니다:

- **Registry**: harbor.cocdev.co.kr/stg-llm/server
- **Tags**: `latest`, `${BUILD_NUMBER}`
- **Notification**: Slack #stg 채널

Jenkinsfile에 정의된 파이프라인이 자동으로 실행됩니다.

## LangChain 학습

이 프로젝트는 LangChain을 사용한 RAG(Retrieval-Augmented Generation) 시스템을 포함하고 있습니다.

### 빠른 시작

```bash
# 1. OpenAI API 키 설정
cp .env.example .env
# .env 파일에서 OPENAI_API_KEY 설정

# 2. 의존성 설치
pip install -r requirements.txt

# 3. 서버 실행
make dev

# 4. API 문서 확인
# http://localhost:8000/docs
```

### 학습 가이드

자세한 학습 가이드는 [LANGCHAIN_GUIDE.md](LANGCHAIN_GUIDE.md)를 참고하세요.

**학습 경로**:
1. **기본**: `examples/01_basic/` - LLM 호출, 프롬프트 템플릿
2. **체인**: `examples/02_chains/` - LCEL, 순차/병렬 체인
3. **RAG**: `examples/03_rag/` - 벡터 스토어, 문서 검색
4. **고급**: `examples/04_advanced/` - API 통합, 프로덕션 패턴

### 예제 실행

```bash
# 기본 채팅 예제
python examples/01_basic/simple_chat.py

# RAG 예제
python examples/03_rag/basic_rag.py

# API 테스트 (서버 실행 후)
python examples/04_advanced/api_test.py
```

## 라이선스

MIT
