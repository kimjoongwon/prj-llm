# 환경별 설정 가이드

## 개요

이 프로젝트는 개발 환경과 배포 환경에 따라 자동으로 OAuth 리다이렉트 URI를 설정합니다.

## 환경 설정 방법

### 1. 개발 환경 (Development)

`.env` 파일 설정:

```bash
LLM_ENVIRONMENT=development
```

**자동 설정되는 값:**
- GitHub Redirect URI: `http://localhost:8000/auth/github/callback`
- Notion Redirect URI: `http://localhost:8000/auth/notion/callback`
- Slack Redirect URI: `http://localhost:8000/auth/slack/callback`

### 2. 배포 환경 (Production)

`.env` 파일 설정:

```bash
LLM_ENVIRONMENT=production
LLM_BASE_URL=https://llm.cocdev.co.kr
```

**자동 설정되는 값:**
- GitHub Redirect URI: `https://llm.cocdev.co.kr/auth/github/callback`
- Notion Redirect URI: `https://llm.cocdev.co.kr/auth/notion/callback`
- Slack Redirect URI: `https://llm.cocdev.co.kr/auth/slack/callback`

## 환경변수 우선순위

자동 설정보다 명시적 설정이 우선합니다.

### 자동 설정 (권장)

```bash
LLM_ENVIRONMENT=production
LLM_BASE_URL=https://llm.cocdev.co.kr
GITHUB_CLIENT_ID=your-client-id
GITHUB_CLIENT_SECRET=your-client-secret
# GITHUB_REDIRECT_URI는 자동 설정됨
```

### 수동 설정 (필요시)

특정 서비스만 다른 URI를 사용해야 할 때:

```bash
LLM_ENVIRONMENT=production
LLM_BASE_URL=https://llm.cocdev.co.kr
GITHUB_CLIENT_ID=your-client-id
GITHUB_CLIENT_SECRET=your-client-secret
GITHUB_REDIRECT_URI=https://custom-domain.com/auth/github/callback  # 수동 설정
```

## OAuth 앱 설정

### GitHub OAuth App 설정

1. https://github.com/settings/developers 접속
2. "New OAuth App" 클릭
3. **Authorization callback URL** 설정:
   - 개발: `http://localhost:8000/auth/github/callback`
   - 배포: `https://llm.cocdev.co.kr/auth/github/callback`

⚠️ **중요**: GitHub 앱 설정의 Redirect URI와 환경변수가 **정확히 일치**해야 합니다!

### Notion OAuth 설정

1. https://www.notion.so/my-integrations 접속
2. "New integration" 클릭
3. Redirect URIs 설정

### Slack OAuth 설정

1. https://api.slack.com/apps 접속
2. "Create New App" 클릭
3. OAuth & Permissions → Redirect URLs 설정

## 환경 확인

서버 시작 시 로그에서 현재 설정을 확인할 수 있습니다:

```
✓ OAuth .env 파일 로드됨: /path/to/.env
🌍 환경: development
🔗 GitHub Redirect URI: http://localhost:8000/auth/github/callback
```

## 트러블슈팅

### OAuth 인증 실패

**증상**: GitHub 로그인 후 "redirect_uri_mismatch" 오류

**해결방법**:
1. GitHub 앱 설정의 Redirect URI 확인
2. `.env` 파일의 `LLM_ENVIRONMENT` 설정 확인
3. 두 값이 정확히 일치하는지 확인
4. 서버 재시작

### 환경 전환

개발 → 배포 환경 전환:

```bash
# .env 파일 수정
LLM_ENVIRONMENT=production  # development → production 변경

# 서버 재시작
python run.py
```

## 참고사항

- `LLM_ENVIRONMENT` 값이 `production`이 아닌 경우 모두 개발 환경으로 간주됩니다
- `LLM_BASE_URL`은 production 환경에서만 사용됩니다
- 각 서비스별로 다른 Redirect URI를 사용하려면 개별 환경변수를 명시하세요
