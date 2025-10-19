"""
GitHub OAuth 인증 서비스

GitHub OAuth 2.0 flow 구현
"""

from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
from typing import Optional, Dict, Any
from ...core.oauth_config import oauth_settings

# Authlib OAuth 클라이언트 설정
config = Config(environ={
    "GITHUB_CLIENT_ID": oauth_settings.github_client_id,
    "GITHUB_CLIENT_SECRET": oauth_settings.github_client_secret,
})

oauth = OAuth(config)

# GitHub OAuth 클라이언트 등록
oauth.register(
    name='github',
    client_id=oauth_settings.github_client_id,
    client_secret=oauth_settings.github_client_secret,
    access_token_url='https://github.com/login/oauth/access_token',
    access_token_params=None,
    authorize_url='https://github.com/login/oauth/authorize',
    authorize_params=None,
    api_base_url='https://api.github.com/',
    client_kwargs={'scope': 'repo user'},
)


class GitHubOAuthService:
    """
    GitHub OAuth 인증 서비스

    OAuth 2.0 authorization code flow 구현
    """

    def __init__(self):
        self.client = oauth.github
        self.redirect_uri = oauth_settings.github_redirect_uri

    def get_authorization_url(self) -> str:
        """
        GitHub 로그인 페이지 URL 생성

        Returns:
            GitHub OAuth 인증 페이지 URL
        """
        return self.client.authorize_redirect_url(
            redirect_uri=self.redirect_uri,
            scope='repo user'
        )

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
        token = await self.client.authorize_access_token(code=code)
        return token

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
        resp = await self.client.get(
            'user',
            token={'access_token': access_token}
        )
        return resp.json()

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
