"""
GitHub OAuth 인증 서비스

GitHub OAuth 2.0 flow 구현
"""

import httpx
from urllib.parse import urlencode
from typing import Dict, Any
from ...core.oauth_config import oauth_settings


class GitHubOAuthService:
    """
    GitHub OAuth 인증 서비스

    OAuth 2.0 authorization code flow 구현
    """

    def __init__(self):
        self.client_id = oauth_settings.github_client_id
        self.client_secret = oauth_settings.github_client_secret
        self.redirect_uri = oauth_settings.github_redirect_uri
        self.authorize_url = "https://github.com/login/oauth/authorize"
        self.token_url = "https://github.com/login/oauth/access_token"
        self.api_base_url = "https://api.github.com"

    def get_authorization_url(self) -> str:
        """
        GitHub 로그인 페이지 URL 생성

        Returns:
            GitHub OAuth 인증 페이지 URL
        """
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": "repo user",
        }
        return f"{self.authorize_url}?{urlencode(params)}"

    async def get_access_token(self, code: str) -> Dict[str, Any]:
        """
        Authorization code로 access token 교환

        Args:
            code: GitHub에서 받은 authorization code

        Returns:
            {
                'access_token': str,
                'token_type': str,
                'scope': str
            }

        Raises:
            Exception: 토큰 교환 실패시
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
                headers={"Accept": "application/json"},
            )
            response.raise_for_status()
            return response.json()

    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Access token으로 사용자 정보 조회

        Args:
            access_token: GitHub access token

        Returns:
            {
                'login': str,
                'id': int,
                'name': str,
                'email': str,
                'avatar_url': str
            }
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.api_base_url}/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                },
            )
            response.raise_for_status()
            return response.json()

    async def validate_token(self, access_token: str) -> bool:
        """
        Access token 유효성 검증

        Args:
            access_token: 검증할 토큰

        Returns:
            토큰이 유효하면 True
        """
        try:
            await self.get_user_info(access_token)
            return True
        except Exception:
            return False


# Singleton 인스턴스
github_oauth = GitHubOAuthService()
