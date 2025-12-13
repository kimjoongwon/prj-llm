from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, List
from pathlib import Path
import os
from dotenv import load_dotenv

# 프로젝트 루트 디렉토리 찾기
ROOT_DIR = Path(__file__).parent.parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

# .env 파일 명시적 로드
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
    print(f"✓ .env 파일 로드됨: {ENV_FILE}")
else:
    print(f"⚠ .env 파일을 찾을 수 없음: {ENV_FILE}")


class Settings(BaseSettings):
    """애플리케이션 설정"""

    # 기본 설정
    APP_NAME: str = "Plate API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 서버 설정
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS 설정
    CORS_ORIGINS: str = "*"
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """CORS_ORIGINS를 문자열 또는 리스트로 파싱"""
        if isinstance(v, str):
            if v == "*":
                return v
            return [origin.strip() for origin in v.split(',')]
        return v

    # 데이터베이스 설정 (추후 사용)
    DATABASE_URL: Optional[str] = None

    class Config:
        env_file = str(ENV_FILE)
        case_sensitive = True
        env_file_encoding = 'utf-8'
        extra = 'ignore'  # .env 파일의 다른 환경변수 무시


settings = Settings()
