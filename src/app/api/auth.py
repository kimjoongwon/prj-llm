"""
OAuth 인증 API

GitHub, Notion, Slack OAuth 인증 flow 엔드포인트
"""

from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from ..services.oauth import github_oauth, notion_oauth, slack_oauth
from ..core.encryption import encrypt_token, decrypt_token
from typing import Optional
from urllib.parse import quote, unquote

router = APIRouter(prefix="/auth", tags=["auth"])


# ===== GitHub OAuth =====

@router.get("/github")
async def github_login():
    """GitHub 로그인 시작"""
    auth_url = github_oauth.get_authorization_url()
    return RedirectResponse(url=auth_url)


@router.get("/github/callback")
async def github_callback(code: str, response: Response):
    """
    GitHub OAuth callback

    Args:
        code: Authorization code from GitHub
    """
    try:
        # Access token 받기
        token_data = await github_oauth.get_access_token(code)
        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(status_code=400, detail="Failed to get access token")

        # 사용자 정보 조회
        user_info = await github_oauth.get_user_info(access_token)

        # 토큰 암호화하여 쿠키에 저장
        encrypted_token = encrypt_token(access_token)
        response = RedirectResponse(url="/settings")
        response.set_cookie(
            key="github_token",
            value=encrypted_token,
            httponly=True,
            max_age=86400 * 30,  # 30일
            secure=False,  # 개발 환경에서는 False, 프로덕션에서는 True
            samesite="lax"
        )

        # 사용자 정보도 저장
        response.set_cookie(
            key="github_username",
            value=user_info.get("login", ""),
            httponly=False,
            max_age=86400 * 30
        )

        return response

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"GitHub OAuth failed: {str(e)}")


@router.post("/github/disconnect")
async def github_disconnect(response: Response):
    """GitHub 연결 해제"""
    response = JSONResponse(content={"message": "GitHub 연결이 해제되었습니다"})
    response.delete_cookie("github_token")
    response.delete_cookie("github_username")
    return response


# ===== Notion OAuth =====

@router.get("/notion")
async def notion_login():
    """Notion 로그인 시작"""
    auth_url = notion_oauth.get_authorization_url()
    return RedirectResponse(url=auth_url)


@router.get("/notion/callback")
async def notion_callback(code: str, response: Response):
    """
    Notion OAuth callback

    Args:
        code: Authorization code from Notion
    """
    try:
        # Access token 받기
        token_data = await notion_oauth.get_access_token(code)
        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(status_code=400, detail="Failed to get access token")

        # Workspace 정보 저장
        workspace_name = token_data.get("workspace_name", "")

        # 토큰 암호화하여 쿠키에 저장
        encrypted_token = encrypt_token(access_token)
        response = RedirectResponse(url="/settings")
        response.set_cookie(
            key="notion_token",
            value=encrypted_token,
            httponly=True,
            max_age=86400 * 30,
            secure=False,
            samesite="lax"
        )

        # workspace_name을 URL 인코딩하여 한글 처리
        encoded_workspace_name = quote(workspace_name, safe='') if workspace_name else ''
        response.set_cookie(
            key="notion_workspace",
            value=encoded_workspace_name,
            httponly=False,
            max_age=86400 * 30
        )

        return response

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Notion OAuth failed: {str(e)}")


@router.post("/notion/disconnect")
async def notion_disconnect(response: Response):
    """Notion 연결 해제"""
    response = JSONResponse(content={"message": "Notion 연결이 해제되었습니다"})
    response.delete_cookie("notion_token")
    response.delete_cookie("notion_workspace")
    return response


# ===== Slack OAuth =====

@router.get("/slack")
async def slack_login():
    """Slack 로그인 시작"""
    auth_url = slack_oauth.get_authorization_url()
    return RedirectResponse(url=auth_url)


@router.get("/slack/callback")
async def slack_callback(code: str, response: Response):
    """
    Slack OAuth callback

    Args:
        code: Authorization code from Slack
    """
    try:
        # Access token 받기
        token_data = await slack_oauth.get_access_token(code)
        bot_token = token_data.get("access_token")
        user_token = token_data.get("authed_user", {}).get("access_token")

        if not bot_token:
            raise HTTPException(status_code=400, detail="Failed to get access token")

        # Team 정보 저장
        team_name = token_data.get("team", {}).get("name", "")

        # 토큰 암호화하여 쿠키에 저장
        encrypted_bot_token = encrypt_token(bot_token)
        response = RedirectResponse(url="/settings")
        response.set_cookie(
            key="slack_bot_token",
            value=encrypted_bot_token,
            httponly=True,
            max_age=86400 * 30,
            secure=False,
            samesite="lax"
        )

        if user_token:
            encrypted_user_token = encrypt_token(user_token)
            response.set_cookie(
                key="slack_user_token",
                value=encrypted_user_token,
                httponly=True,
                max_age=86400 * 30,
                secure=False,
                samesite="lax"
            )

        # team_name을 URL 인코딩하여 한글 처리
        encoded_team_name = quote(team_name, safe='') if team_name else ''
        response.set_cookie(
            key="slack_team",
            value=encoded_team_name,
            httponly=False,
            max_age=86400 * 30
        )

        return response

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Slack OAuth failed: {str(e)}")


@router.post("/slack/disconnect")
async def slack_disconnect(response: Response):
    """Slack 연결 해제"""
    response = JSONResponse(content={"message": "Slack 연결이 해제되었습니다"})
    response.delete_cookie("slack_bot_token")
    response.delete_cookie("slack_user_token")
    response.delete_cookie("slack_team")
    return response
