"""
UI 라우트

Jinja2 템플릿 렌더링 엔드포인트
"""

import os
from dotenv import load_dotenv
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from ..core.encryption import decrypt_token
from typing import Optional, Tuple

# .env 파일 로드
load_dotenv()

router = APIRouter(tags=["ui"])

# Jinja2 템플릿 설정
templates = Jinja2Templates(directory="src/app/templates")


def get_token_from_cookie(request: Request, cookie_name: str) -> Optional[str]:
    """
    쿠키에서 토큰 가져오기 및 복호화

    Args:
        request: FastAPI Request
        cookie_name: 쿠키 이름

    Returns:
        복호화된 토큰 또는 None
    """
    encrypted_token = request.cookies.get(cookie_name)
    if not encrypted_token:
        return None

    try:
        return decrypt_token(encrypted_token)
    except Exception:
        return None


def check_openai_api_key() -> Tuple[bool, str]:
    """
    OpenAI API 키 상태 확인

    Returns:
        (is_valid, status_message) 튜플
    """
    api_key = os.getenv("OPENAI_API_KEY", "")
    
    if not api_key:
        return False, "미설정"
    
    if api_key.startswith("your-") or api_key == "your-openai-api-key-here":
        return False, "기본값 (변경 필요)"
    
    # 키 형식 기본 검증 (sk-로 시작하는지)
    if not api_key.startswith("sk-"):
        return False, "잘못된 형식"
    
    return True, "설정됨"


@router.get("/", response_class=HTMLResponse)
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """대시보드 페이지"""
    # OAuth 연결 상태 확인
    github_connected = get_token_from_cookie(request, "github_token") is not None
    notion_connected = get_token_from_cookie(request, "notion_token") is not None
    slack_connected = get_token_from_cookie(request, "slack_bot_token") is not None
    
    # OpenAI API 키 상태 확인
    openai_valid, openai_status = check_openai_api_key()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "github_connected": github_connected,
            "notion_connected": notion_connected,
            "slack_connected": slack_connected,
            "openai_valid": openai_valid,
            "openai_status": openai_status,
        }
    )


@router.get("/settings", response_class=HTMLResponse)
async def settings(request: Request):
    """설정 페이지"""
    # OAuth 연결 상태 및 정보
    github_connected = get_token_from_cookie(request, "github_token") is not None
    github_username = request.cookies.get("github_username", "")

    notion_connected = get_token_from_cookie(request, "notion_token") is not None
    notion_workspace = request.cookies.get("notion_workspace", "")

    slack_connected = get_token_from_cookie(request, "slack_bot_token") is not None
    slack_team = request.cookies.get("slack_team", "")

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "github_connected": github_connected,
            "github_username": github_username,
            "notion_connected": notion_connected,
            "notion_workspace": notion_workspace,
            "slack_connected": slack_connected,
            "slack_team": slack_team,
        }
    )


@router.get("/workflow", response_class=HTMLResponse)
async def workflow(request: Request):
    """워크플로우 페이지"""
    return templates.TemplateResponse(
        "workflow.html",
        {"request": request}
    )
