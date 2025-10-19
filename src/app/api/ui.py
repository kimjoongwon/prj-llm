"""
UI 라우트

Jinja2 템플릿 렌더링 엔드포인트
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from ..core.encryption import decrypt_token
from typing import Optional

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


@router.get("/", response_class=HTMLResponse)
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """대시보드 페이지"""
    # OAuth 연결 상태 확인
    github_connected = get_token_from_cookie(request, "github_token") is not None
    notion_connected = get_token_from_cookie(request, "notion_token") is not None
    slack_connected = get_token_from_cookie(request, "slack_bot_token") is not None

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "github_connected": github_connected,
            "notion_connected": notion_connected,
            "slack_connected": slack_connected,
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
