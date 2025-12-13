"""
Notion OAuth 인증 서비스

Notion OAuth 2.0 flow 구현
"""

import httpx
import base64
from typing import Dict, Any
from ...core.oauth_config import oauth_settings


class NotionOAuthService:
    """
    Notion OAuth 인증 서비스

    OAuth 2.0 authorization code flow 구현
    """

    def __init__(self):
        self.client_id = oauth_settings.notion_client_id
        self.client_secret = oauth_settings.notion_client_secret
        self.redirect_uri = oauth_settings.notion_redirect_uri
        self.auth_url = "https://api.notion.com/v1/oauth/authorize"
        self.token_url = "https://api.notion.com/v1/oauth/token"
        self.api_version = "2022-06-28"

    def get_authorization_url(self) -> str:
        """
        Notion 로그인 페이지 URL 생성

        Returns:
            Notion OAuth 인증 페이지 URL
        """
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "owner": "user",  # workspace owner만 허용
        }

        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"{self.auth_url}?{query_string}"

    async def get_access_token(self, code: str) -> Dict[str, Any]:
        """
        Authorization code로 access token 교환

        Args:
            code: Notion에서 받은 authorization code

        Returns:
            {
                'access_token': str,
                'workspace_id': str,
                'workspace_name': str,
                'workspace_icon': str,
                'bot_id': str,
                'owner': {
                    'user': {
                        'id': str,
                        'name': str,
                        'avatar_url': str
                    }
                }
            }

        Raises:
            httpx.HTTPError: 토큰 교환 실패시
        """
        # Basic Auth 헤더 직접 생성 (인코딩 문제 방지)
        credentials = f"{self.client_id}:{self.client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode('utf-8')).decode('ascii')
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
                headers={
                    "Authorization": f"Basic {encoded_credentials}",
                    "Notion-Version": self.api_version,
                    "Content-Type": "application/json",
                }
            )
            response.raise_for_status()
            return response.json()

    async def get_databases(self, access_token: str) -> Dict[str, Any]:
        """
        Workspace의 데이터베이스 목록 조회

        Args:
            access_token: Notion access token

        Returns:
            {
                'results': [
                    {
                        'id': str,
                        'title': str,
                        'properties': {...}
                    }
                ]
            }
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.notion.com/v1/search",
                json={
                    "filter": {
                        "value": "database",
                        "property": "object"
                    }
                },
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Notion-Version": self.api_version,
                }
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
            await self.get_databases(access_token)
            return True
        except Exception:
            return False


# Singleton 인스턴스
notion_oauth = NotionOAuthService()
