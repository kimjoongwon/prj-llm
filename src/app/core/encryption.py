"""
토큰 암호화/복호화 유틸리티

OAuth 토큰을 안전하게 저장하기 위한 Fernet 암호화 구현
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet
from typing import Optional

# 프로젝트 루트 디렉토리 찾기
ROOT_DIR = Path(__file__).parent.parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

# .env 파일 명시적 로드
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
    print(f"✓ Encryption .env 파일 로드됨: {ENV_FILE}")
else:
    print(f"⚠ Encryption .env 파일을 찾을 수 없음: {ENV_FILE}")


class TokenEncryption:
    """
    토큰 암호화 관리자 (Singleton)

    환경변수 ENCRYPTION_KEY를 사용하여 토큰을 암호화/복호화
    키가 없으면 새로 생성 (개발 환경용)
    """

    _instance: Optional['TokenEncryption'] = None
    _cipher: Optional[Fernet] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._cipher is None:
            encryption_key = os.getenv("ENCRYPTION_KEY")

            if not encryption_key:
                # 개발 환경: 키가 없으면 새로 생성
                print("⚠️  ENCRYPTION_KEY not found. Generating new key for development.")
                print("🔐 For production, set ENCRYPTION_KEY in .env file")
                encryption_key = Fernet.generate_key().decode()
                print(f"   Generated key: {encryption_key}")

            # 키가 문자열이면 바이트로 변환
            if isinstance(encryption_key, str):
                encryption_key = encryption_key.encode()

            self._cipher = Fernet(encryption_key)

    def encrypt(self, token: str) -> str:
        """
        토큰을 암호화하여 Base64 문자열로 반환

        Args:
            token: 암호화할 원본 토큰

        Returns:
            Base64 인코딩된 암호화 토큰
        """
        if not token:
            return ""

        encrypted = self._cipher.encrypt(token.encode())
        return encrypted.decode()

    def decrypt(self, encrypted_token: str) -> str:
        """
        암호화된 토큰을 복호화

        Args:
            encrypted_token: 암호화된 토큰

        Returns:
            복호화된 원본 토큰

        Raises:
            cryptography.fernet.InvalidToken: 토큰이 유효하지 않을 때
        """
        if not encrypted_token:
            return ""

        decrypted = self._cipher.decrypt(encrypted_token.encode())
        return decrypted.decode()


# Singleton 인스턴스 생성
encryption = TokenEncryption()


# 편의 함수
def encrypt_token(token: str) -> str:
    """토큰 암호화 편의 함수"""
    return encryption.encrypt(token)


def decrypt_token(encrypted_token: str) -> str:
    """토큰 복호화 편의 함수"""
    return encryption.decrypt(encrypted_token)
