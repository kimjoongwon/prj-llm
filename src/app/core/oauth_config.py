"""
OAuth 설정 모델

GitHub, Notion, Slack OAuth 클라이언트 설정을 관리
"""

from pydantic_settings import BaseSettings
from typing import Optional


class OAuthSettings(BaseSettings):
    """
    OAuth 클라이언트 설정

    환경변수에서 OAuth 관련 설정을 로드
    """

    # GitHub OAuth
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/auth/github/callback"

    # Notion OAuth
    notion_client_id: str = ""
    notion_client_secret: str = ""
    notion_redirect_uri: str = "http://localhost:8000/auth/notion/callback"

    # Slack OAuth
    slack_client_id: str = ""
    slack_client_secret: str = ""
    slack_redirect_uri: str = "http://localhost:8000/auth/slack/callback"

    # 암호화 키
    encryption_key: Optional[str] = None

    # 세션 설정
    session_secret_key: str = "development-secret-key-change-in-production"
    session_max_age: int = 86400  # 24시간

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # .env 파일의 다른 환경변수 무시


# Singleton 인스턴스
oauth_settings = OAuthSettings()
