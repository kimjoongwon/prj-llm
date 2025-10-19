# Plate Automation - Zapier 대체 자동화 시스템

**Notion → GitHub → Slack** 자동화 워크플로우를 LangChain과 HTMX로 구현한 시스템입니다.

## 🎯 주요 기능

1. **Notion Task 생성 → GitHub Branch 자동 생성**
2. **담당자에게 Slack DM 자동 전송**
3. **OAuth 2.0 기반 안전한 인증**
4. **HTMX 기반 SPA 수준 UX**
5. **LangChain Agent 자동 워크플로우**

---

## 🏗️ 시스템 아키텍처

```
┌─────────────────┐
│   사용자 (UI)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  FastAPI + HTMX │  ← Jinja2 SSR
│  (Python SSR)   │
└────────┬────────┘
         │
         ├──────► GitHub OAuth  ─► GitHub API
         ├──────► Notion OAuth  ─► Notion API
         ├──────► Slack OAuth   ─► Slack API
         │
         ▼
┌─────────────────┐
│ LangChain Agent │  ← OpenAI GPT-4o-mini
│  Workflow       │
└─────────────────┘
```

---

## 📦 설치 방법

### 1. 패키지 설치

```bash
# Poetry 사용시
poetry install

# pip 사용시
pip install -r requirements.txt
```

### 2. 환경 변수 설정

`.env` 파일 생성:

```bash
cp .env.example .env
```

#### OpenAI API Key 설정
```env
OPENAI_API_KEY=your-openai-api-key-here
```

#### GitHub OAuth App 생성
1. https://github.com/settings/developers → New OAuth App
2. 설정:
   - Application name: `Plate Automation`
   - Homepage URL: `http://localhost:8000`
   - Callback URL: `http://localhost:8000/auth/github/callback`
3. `.env`에 추가:
   ```env
   GITHUB_CLIENT_ID=your-github-client-id
   GITHUB_CLIENT_SECRET=your-github-client-secret
   ```

#### Notion OAuth Integration 생성
1. https://www.notion.so/my-integrations → New integration
2. 설정:
   - Name: `Plate Automation`
   - Associated workspace: 본인 workspace
   - Type: Public Integration
   - Redirect URIs: `http://localhost:8000/auth/notion/callback`
3. `.env`에 추가:
   ```env
   NOTION_CLIENT_ID=your-notion-client-id
   NOTION_CLIENT_SECRET=your-notion-client-secret
   ```

#### Slack App 생성
1. https://api.slack.com/apps → Create New App
2. 설정:
   - App Name: `Plate Automation`
   - Workspace: 본인 workspace
   - OAuth Redirect URLs: `http://localhost:8000/auth/slack/callback`
   - Bot Token Scopes:
     - `chat:write`
     - `users:read`
     - `channels:read`
     - `im:write`
3. `.env`에 추가:
   ```env
   SLACK_CLIENT_ID=your-slack-client-id
   SLACK_CLIENT_SECRET=your-slack-client-secret
   ```

#### 암호화 키 생성
```bash
# 터미널에서 실행
openssl rand -hex 32
```

`.env`에 추가:
```env
ENCRYPTION_KEY=your-32-byte-hex-key
SESSION_SECRET_KEY=your-session-secret-key
```

---

## 🚀 실행 방법

### 개발 서버 실행

```bash
uvicorn src.app.main:app --reload
```

또는

```bash
python run.py
```

서버가 실행되면: http://localhost:8000

---

## 📖 사용 가이드

### 1. OAuth 연결 설정

1. http://localhost:8000/settings 접속
2. **GitHub 연결** 클릭 → GitHub 로그인
3. **Notion 연결** 클릭 → Notion workspace 선택
4. **Slack 연결** 클릭 → Slack workspace 선택

### 2. 워크플로우 실행

#### 방법 1: 대시보드에서 빠른 실행

1. http://localhost:8000/dashboard
2. **워크플로우 실행** 버튼 클릭

#### 방법 2: 워크플로우 페이지에서 상세 설정

1. http://localhost:8000/workflow
2. 폼 작성:
   - **Task 이름**: `사용자 인증 기능 구현`
   - **Repository**: `username/repo-name`
   - **담당자 Slack ID**: `@john.doe`
   - **Base Branch**: `main` (기본값)
3. **워크플로우 실행** 클릭

### 3. 실행 결과 확인

워크플로우가 자동으로:
1. ✅ GitHub에서 `feature/task-name` branch 생성
2. ✅ Slack으로 담당자에게 DM 전송
   ```
   🚀 새로운 Task가 할당되었습니다!

   📋 Task: 사용자 인증 기능 구현
   🌿 Branch: feature/user-authentication
   🔗 Repository: username/repo-name

   시작해주세요!
   ```

### 4. 히스토리 조회

- http://localhost:8000/workflow → 실행 기록 섹션
- 최근 10개 실행 기록 확인 가능

---

## 🔧 기술 스택

### Backend
- **FastAPI**: Python 웹 프레임워크
- **LangChain**: Agent 워크플로우
- **OpenAI GPT-4o-mini**: LLM
- **Authlib**: OAuth 2.0 클라이언트
- **Cryptography**: 토큰 암호화
- **SQLite**: 데이터 저장

### Frontend
- **Jinja2**: 서버 사이드 템플릿
- **HTMX**: SPA 수준 UX
- **Tailwind CSS**: 스타일링

### 외부 API
- **GitHub API**: Branch 생성
- **Notion API**: Database 조회
- **Slack API**: 메시지 전송

---

## 📊 프로젝트 구조

```
plate/
├── src/app/
│   ├── api/
│   │   ├── auth.py           # OAuth 인증 라우트
│   │   ├── ui.py             # UI 렌더링 라우트
│   │   ├── workflow.py       # Workflow API
│   │   └── langchain.py      # LangChain RAG API
│   ├── core/
│   │   ├── encryption.py     # 토큰 암호화
│   │   └── oauth_config.py   # OAuth 설정
│   ├── services/
│   │   ├── oauth/            # OAuth 서비스
│   │   │   ├── github.py
│   │   │   ├── notion.py
│   │   │   └── slack.py
│   │   └── automation/       # LangChain Tools
│   │       ├── github_tool.py
│   │       ├── notion_tool.py
│   │       ├── slack_tool.py
│   │       └── workflow_agent.py
│   ├── models/
│   │   └── database.py       # 데이터베이스 모델
│   ├── templates/            # Jinja2 템플릿
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── settings.html
│   │   └── workflow.html
│   ├── static/               # CSS, JS
│   │   ├── css/main.css
│   │   └── js/
│   └── main.py               # FastAPI 앱
├── data/                     # SQLite DB, Vector DB
├── examples/                 # LangChain 학습 예제
│   └── 05_advanced_rag/
├── requirements.txt
├── pyproject.toml
└── .env.example
```

---

## 🔐 보안

### 토큰 암호화
- **Fernet 대칭 암호화** 사용
- 모든 OAuth 토큰은 암호화되어 쿠키에 저장
- `ENCRYPTION_KEY` 환경변수로 키 관리

### 쿠키 보안
- `HttpOnly`: JavaScript 접근 차단
- `SameSite=Lax`: CSRF 방지
- `Secure`: HTTPS에서만 전송 (프로덕션)

### 환경변수 관리
- `.env` 파일은 Git에서 제외 (`.gitignore`)
- `.env.example`로 템플릿 제공

---

## 🚀 프로덕션 배포

### 1. 환경변수 업데이트

프로덕션 `.env`:
```env
# Redirect URI를 프로덕션 도메인으로 변경
GITHUB_REDIRECT_URI=https://your-domain.com/auth/github/callback
NOTION_REDIRECT_URI=https://your-domain.com/auth/notion/callback
SLACK_REDIRECT_URI=https://your-domain.com/auth/slack/callback
```

### 2. Docker 배포

```bash
docker build -t plate-automation .
docker run -p 8000:8000 --env-file .env plate-automation
```

### 3. HTTPS 설정

- Nginx + Let's Encrypt
- 또는 Cloudflare Tunnel

---

## 🆚 Zapier vs Plate Automation

| 항목 | Zapier | Plate Automation |
|------|--------|------------------|
| **가격** | $20-50/월 | ~$5-10/월 (OpenAI API) |
| **커스터마이징** | 제한적 | 완전 제어 |
| **확장성** | Zapier 종속 | 자유롭게 확장 |
| **데이터 보안** | 제3자 서버 | 자체 서버 |
| **학습곡선** | 낮음 | 중간 |

---

## 🤝 기여

Pull Request 환영합니다!

---

## 📝 라이선스

MIT License

---

## 💡 다음 단계

### 즉시 가능한 확장
- [ ] Notion Database Trigger (Webhook)
- [ ] 여러 워크플로우 저장/관리
- [ ] Cron 스케줄링
- [ ] 이메일 알림 추가
- [ ] Slack 채널 선택

### 고급 기능
- [ ] PostgreSQL 마이그레이션
- [ ] Redis 캐싱
- [ ] Celery 백그라운드 작업
- [ ] Docker Compose 배포
- [ ] 모니터링 (Sentry, Grafana)

Happy Automating! 🚀
