"""
Slack OAuth 인증 서비스

Slack OAuth 2.0 flow 구현
"""

import httpx
from typing import Dict, Any
from ...core.oauth_config import oauth_settings


class SlackOAuthService:
    """
    Slack OAuth 인증 서비스

    OAuth 2.0 authorization code flow 구현
    """

    def __init__(self):
        self.client_id = oauth_settings.slack_client_id
        self.client_secret = oauth_settings.slack_client_secret
        self.redirect_uri = oauth_settings.slack_redirect_uri
        self.auth_url = "https://slack.com/oauth/v2/authorize"
        self.token_url = "https://slack.com/api/oauth.v2.access"

    def get_authorization_url(self) -> str:
        """
        Slack 로그인 페이지 URL 생성

        Returns:
            Slack OAuth 인증 페이지 URL
        """
        scopes = [
            "chat:write",           # 메시지 전송
            "users:read",           # 사용자 정보 조회
            "channels:read",        # 채널 목록 조회
            "im:write",             # DM 전송
        ]

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": ",".join(scopes),
            "user_scope": "identity.basic,identity.email",
        }

        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"{self.auth_url}?{query_string}"

    async def get_access_token(self, code: str) -> Dict[str, Any]:
        """
        Authorization code로 access token 교환

        Args:
            code: Slack에서 받은 authorization code

        Returns:
            {
                'access_token': str,
                'token_type': str,
                'scope': str,
                'bot_user_id': str,
                'app_id': str,
                'team': {
                    'id': str,
                    'name': str
                },
                'authed_user': {
                    'id': str,
                    'access_token': str,
                    'token_type': str
                }
            }

        Raises:
            httpx.HTTPError: 토큰 교환 실패시
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                }
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("ok"):
                raise Exception(f"Slack OAuth error: {data.get('error')}")

            return data

    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Access token으로 사용자 정보 조회

        Args:
            access_token: Slack user access token

        Returns:
            {
                'user': {
                    'id': str,
                    'name': str,
                    'email': str
                }
            }
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://slack.com/api/users.identity",
                headers={
                    "Authorization": f"Bearer {access_token}"
                }
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("ok"):
                raise Exception(f"Slack API error: {data.get('error')}")

            return data

    async def send_message(
        self,
        bot_token: str,
        channel: str,
        text: str,
        blocks: list = None
    ) -> Dict[str, Any]:
        """
        Slack 메시지 전송

        Args:
            bot_token: Slack bot access token
            channel: 채널 ID 또는 사용자 ID
            text: 메시지 텍스트
            blocks: Slack Block Kit 블록 (선택사항)

        Returns:
            {
                'ok': bool,
                'channel': str,
                'ts': str,
                'message': {...}
            }
        """
        async with httpx.AsyncClient() as client:
            payload = {
                "channel": channel,
                "text": text,
            }

            if blocks:
                payload["blocks"] = blocks

            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                json=payload,
                headers={
                    "Authorization": f"Bearer {bot_token}",
                    "Content-Type": "application/json"
                }
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("ok"):
                raise Exception(f"Slack send message error: {data.get('error')}")

            return data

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
slack_oauth = SlackOAuthService()
