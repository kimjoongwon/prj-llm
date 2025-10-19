"""
데이터베이스 모델

SQLite 기반 OAuth 연결 및 워크플로우 히스토리 저장
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ServiceType(str, Enum):
    """연결 서비스 타입"""
    GITHUB = "github"
    NOTION = "notion"
    SLACK = "slack"


class WorkflowStatus(str, Enum):
    """워크플로우 실행 상태"""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"


class OAuthConnection(BaseModel):
    """
    OAuth 연결 정보 모델

    암호화된 토큰과 메타데이터를 저장
    """
    id: Optional[int] = None
    service: ServiceType
    encrypted_token: str
    username: Optional[str] = None
    workspace: Optional[str] = None
    team: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        json_schema_extra = {
            "example": {
                "service": "github",
                "encrypted_token": "encrypted_base64_token",
                "username": "john_doe",
                "created_at": "2024-01-01T00:00:00",
            }
        }


class WorkflowExecution(BaseModel):
    """
    워크플로우 실행 기록 모델

    실행 결과 및 메타데이터 저장
    """
    id: Optional[int] = None
    task_name: str
    repository: str
    assignee: str
    branch_name: Optional[str] = None
    branch_url: Optional[str] = None
    status: WorkflowStatus
    message: str
    output: Optional[str] = None
    error: Optional[str] = None
    executed_at: datetime = Field(default_factory=datetime.now)

    class Config:
        json_schema_extra = {
            "example": {
                "task_name": "사용자 인증 기능 구현",
                "repository": "username/repo-name",
                "assignee": "@john.doe",
                "branch_name": "feature/user-authentication",
                "status": "success",
                "message": "워크플로우 실행 완료",
            }
        }


# ===== 데이터베이스 매니저 (SQLite) =====

import sqlite3
import json
from pathlib import Path


class DatabaseManager:
    """
    SQLite 데이터베이스 매니저

    OAuth 연결 및 워크플로우 히스토리 관리
    """

    def __init__(self, db_path: str = "./data/automation.db"):
        """
        데이터베이스 초기화

        Args:
            db_path: SQLite 데이터베이스 파일 경로
        """
        self.db_path = db_path

        # 디렉토리 생성
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # 테이블 생성
        self._create_tables()

    def _create_tables(self):
        """테이블 생성"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # OAuth 연결 테이블
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS oauth_connections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL UNIQUE,
                    encrypted_token TEXT NOT NULL,
                    username TEXT,
                    workspace TEXT,
                    team TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            # 워크플로우 실행 기록 테이블
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workflow_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_name TEXT NOT NULL,
                    repository TEXT NOT NULL,
                    assignee TEXT NOT NULL,
                    branch_name TEXT,
                    branch_url TEXT,
                    status TEXT NOT NULL,
                    message TEXT NOT NULL,
                    output TEXT,
                    error TEXT,
                    executed_at TEXT NOT NULL
                )
            """)

            conn.commit()

    # ===== OAuth Connections =====

    def save_connection(self, connection: OAuthConnection) -> int:
        """
        OAuth 연결 저장 (Upsert)

        Args:
            connection: OAuth 연결 정보

        Returns:
            저장된 ID
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO oauth_connections
                (service, encrypted_token, username, workspace, team, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                connection.service.value,
                connection.encrypted_token,
                connection.username,
                connection.workspace,
                connection.team,
                connection.created_at.isoformat(),
                datetime.now().isoformat(),
            ))

            conn.commit()
            return cursor.lastrowid

    def get_connection(self, service: ServiceType) -> Optional[OAuthConnection]:
        """
        OAuth 연결 조회

        Args:
            service: 서비스 타입

        Returns:
            연결 정보 또는 None
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM oauth_connections WHERE service = ?
            """, (service.value,))

            row = cursor.fetchone()
            if not row:
                return None

            return OAuthConnection(
                id=row[0],
                service=ServiceType(row[1]),
                encrypted_token=row[2],
                username=row[3],
                workspace=row[4],
                team=row[5],
                created_at=datetime.fromisoformat(row[6]),
                updated_at=datetime.fromisoformat(row[7]),
            )

    def delete_connection(self, service: ServiceType):
        """
        OAuth 연결 삭제

        Args:
            service: 서비스 타입
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM oauth_connections WHERE service = ?", (service.value,))
            conn.commit()

    # ===== Workflow Executions =====

    def save_execution(self, execution: WorkflowExecution) -> int:
        """
        워크플로우 실행 기록 저장

        Args:
            execution: 실행 기록

        Returns:
            저장된 ID
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO workflow_executions
                (task_name, repository, assignee, branch_name, branch_url,
                 status, message, output, error, executed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                execution.task_name,
                execution.repository,
                execution.assignee,
                execution.branch_name,
                execution.branch_url,
                execution.status.value,
                execution.message,
                execution.output,
                execution.error,
                execution.executed_at.isoformat(),
            ))

            conn.commit()
            return cursor.lastrowid

    def get_executions(self, limit: int = 50) -> List[WorkflowExecution]:
        """
        워크플로우 실행 기록 조회 (최신순)

        Args:
            limit: 조회 개수

        Returns:
            실행 기록 리스트
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM workflow_executions
                ORDER BY executed_at DESC
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()

            return [
                WorkflowExecution(
                    id=row[0],
                    task_name=row[1],
                    repository=row[2],
                    assignee=row[3],
                    branch_name=row[4],
                    branch_url=row[5],
                    status=WorkflowStatus(row[6]),
                    message=row[7],
                    output=row[8],
                    error=row[9],
                    executed_at=datetime.fromisoformat(row[10]),
                )
                for row in rows
            ]


# Singleton 인스턴스
db_manager = DatabaseManager()
