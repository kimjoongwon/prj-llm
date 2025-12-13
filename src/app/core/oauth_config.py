"""
OAuth 설정 모델

GitHub, Notion, Slack OAuth 클라이언트 설정을 관리
"""

from pydantic_settings import BaseSettings
from pydantic import model_validator
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv
import os

# 프로젝트 루트 디렉토리 찾기
ROOT_DIR = Path(__file__).parent.parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

# .env 파일 명시적 로드
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
    print(f"✓ OAuth .env 파일 로드됨: {ENV_FILE}")
else:
    print(f"⚠ OAuth .env 파일을 찾을 수 없음: {ENV_FILE}")


class OAuthSettings(BaseSettings):
    """
    OAuth 클라이언트 설정

    환경변수에서 OAuth 관련 설정을 로드
    환경(개발/배포)에 따라 리다이렉트 URI 자동 설정
    """

    # 환경 설정
    llm_environment: str = "development"  # development, production
    llm_base_url: Optional[str] = None  # 배포 환경의 베이스 URL

    # GitHub OAuth
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: Optional[str] = None

    # Notion OAuth
    notion_client_id: str = ""
    notion_client_secret: str = ""
    notion_redirect_uri: Optional[str] = None

    # Slack OAuth
    slack_client_id: str = ""
    slack_client_secret: str = ""
    slack_redirect_uri: Optional[str] = None

    # 암호화 키
    encryption_key: Optional[str] = None

    # 세션 설정
    session_secret_key: str = "development-secret-key-change-in-production"
    session_max_age: int = 86400  # 24시간

    @model_validator(mode='after')
    def set_redirect_uris(self):
        """
        환경에 따라 리다이렉트 URI 자동 설정
        
        - development: http://localhost:8000
        - production: https://llm.cocdev.co.kr
        """
        # 베이스 URL 결정
        if self.llm_environment == "production":
            base = self.llm_base_url or "https://llm.cocdev.co.kr"
        else:
            base = "http://localhost:8000"
        
        # 리다이렉트 URI가 환경변수로 명시되지 않은 경우 자동 설정
        if not self.github_redirect_uri:
            self.github_redirect_uri = f"{base}/auth/github/callback"
        
        if not self.notion_redirect_uri:
            self.notion_redirect_uri = f"{base}/auth/notion/callback"
        
        if not self.slack_redirect_uri:
            self.slack_redirect_uri = f"{base}/auth/slack/callback"
        
        print(f"🌍 환경: {self.llm_environment}")
        print(f"🔗 GitHub Redirect URI: {self.github_redirect_uri}")
        
        return self

    class Config:
        env_file = str(ENV_FILE)
        case_sensitive = False
        env_file_encoding = 'utf-8'
        extra = "ignore"  # .env 파일의 다른 환경변수 무시


# Singleton 인스턴스
oauth_settings = OAuthSettings()
