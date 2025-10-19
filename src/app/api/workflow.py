"""
Workflow API

워크플로우 실행 및 관리 엔드포인트
"""

import os
from fastapi import APIRouter, Request, HTTPException, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from ..services.automation import create_workflow_agent
from ..core.encryption import decrypt_token

router = APIRouter(prefix="/api/workflow", tags=["workflow"])


# 워크플로우 실행 히스토리 (메모리 저장)
execution_history: List[Dict[str, Any]] = []


class WorkflowExecuteRequest(BaseModel):
    """워크플로우 실행 요청"""
    task_name: str
    repository: str
    assignee: str
    from_branch: Optional[str] = "main"


def get_token_from_cookie(request: Request, cookie_name: str) -> Optional[str]:
    """쿠키에서 토큰 가져오기 및 복호화"""
    encrypted_token = request.cookies.get(cookie_name)
    if not encrypted_token:
        return None

    try:
        return decrypt_token(encrypted_token)
    except Exception:
        return None


@router.post("/execute", response_class=HTMLResponse)
async def execute_workflow(
    request: Request,
    task_name: str = Form(...),
    repository: str = Form(...),
    assignee: str = Form(...),
    from_branch: str = Form("main")
):
    """
    워크플로우 실행

    Args:
        task_name: Task 이름
        repository: GitHub repository
        assignee: Slack 담당자
        from_branch: Base branch
    """
    # OAuth 토큰 가져오기
    github_token = get_token_from_cookie(request, "github_token")
    notion_token = get_token_from_cookie(request, "notion_token")
    slack_bot_token = get_token_from_cookie(request, "slack_bot_token")
    openai_api_key = os.getenv("OPENAI_API_KEY")

    # 연결 확인
    missing_connections = []
    if not github_token:
        missing_connections.append("GitHub")
    if not notion_token:
        missing_connections.append("Notion")
    if not slack_bot_token:
        missing_connections.append("Slack")

    if missing_connections:
        error_html = f"""
        <div class="message-error">
            <h4 class="font-bold">❌ 연결 오류</h4>
            <p>다음 서비스가 연결되지 않았습니다: {', '.join(missing_connections)}</p>
            <a href="/settings" class="text-indigo-600 hover:underline">설정으로 이동 →</a>
        </div>
        """
        return HTMLResponse(content=error_html)

    try:
        # Workflow Agent 생성
        agent = create_workflow_agent(
            github_token=github_token,
            notion_token=notion_token,
            slack_bot_token=slack_bot_token,
            openai_api_key=openai_api_key
        )

        # 워크플로우 실행
        result = agent.execute_workflow(
            task_name=task_name,
            repository=repository,
            assignee=assignee,
            from_branch=from_branch
        )

        # 히스토리 저장
        execution_record = {
            "id": len(execution_history) + 1,
            "task_name": task_name,
            "repository": repository,
            "assignee": assignee,
            "branch_name": result.get("branch_name"),
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "output": result.get("output", ""),
            "branch_url": result.get("branch_url"),
            "timestamp": datetime.now().isoformat(),
        }
        execution_history.insert(0, execution_record)  # 최신순

        # 성공/실패 메시지 HTML
        if result.get("success"):
            return HTMLResponse(content=f"""
            <div class="message-success fade-in">
                <h4 class="font-bold">✅ 워크플로우 실행 성공!</h4>
                <p class="mt-2">{result.get('message', '')}</p>
                <div class="mt-3 space-y-1 text-sm">
                    <p><strong>Branch:</strong> {result.get('branch_name', '')}</p>
                    <p><strong>URL:</strong> <a href="{result.get('branch_url', '')}" target="_blank" class="text-blue-600 hover:underline">{result.get('branch_url', '')}</a></p>
                </div>
                <details class="mt-3">
                    <summary class="cursor-pointer text-sm font-medium">Agent 실행 로그</summary>
                    <pre class="mt-2 text-xs bg-gray-50 p-2 rounded overflow-auto max-h-40">{result.get('output', '')}</pre>
                </details>
            </div>
            """)
        else:
            return HTMLResponse(content=f"""
            <div class="message-error fade-in">
                <h4 class="font-bold">❌ 워크플로우 실행 실패</h4>
                <p class="mt-2">{result.get('message', '')}</p>
                <details class="mt-3">
                    <summary class="cursor-pointer text-sm font-medium">에러 상세</summary>
                    <pre class="mt-2 text-xs bg-red-50 p-2 rounded">{result.get('error', '')}</pre>
                </details>
            </div>
            """)

    except Exception as e:
        return HTMLResponse(content=f"""
        <div class="message-error fade-in">
            <h4 class="font-bold">❌ 시스템 오류</h4>
            <p class="mt-2">워크플로우 실행 중 오류가 발생했습니다.</p>
            <pre class="mt-3 text-xs bg-red-50 p-2 rounded">{str(e)}</pre>
        </div>
        """)


@router.get("/history", response_class=HTMLResponse)
async def get_workflow_history():
    """워크플로우 실행 히스토리 조회"""
    if not execution_history:
        return HTMLResponse(content="""
        <div class="text-center py-8">
            <svg class="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"></path>
            </svg>
            <p class="mt-2 text-sm text-gray-500">아직 실행 기록이 없습니다.</p>
        </div>
        """)

    # 히스토리 HTML 생성
    history_html = '<div class="space-y-4">'

    for record in execution_history[:10]:  # 최근 10개만
        status_class = "status-success" if record["success"] else "status-error"
        status_text = "성공" if record["success"] else "실패"
        status_icon = "✅" if record["success"] else "❌"

        history_html += f"""
        <div class="border rounded-lg p-4 hover-card">
            <div class="flex items-center justify-between">
                <div class="flex-1">
                    <h4 class="font-medium text-gray-900">{record['task_name']}</h4>
                    <p class="text-sm text-gray-500 mt-1">
                        Repository: {record['repository']} •
                        Branch: {record.get('branch_name', 'N/A')}
                    </p>
                </div>
                <span class="status-badge {status_class}">{status_icon} {status_text}</span>
            </div>
            <div class="mt-3 text-xs text-gray-500">
                {record['timestamp']}
            </div>
        </div>
        """

    history_html += '</div>'

    return HTMLResponse(content=history_html)


@router.get("/status")
async def get_workflow_status(request: Request):
    """워크플로우 연결 상태 확인"""
    github_connected = get_token_from_cookie(request, "github_token") is not None
    notion_connected = get_token_from_cookie(request, "notion_token") is not None
    slack_connected = get_token_from_cookie(request, "slack_bot_token") is not None

    return {
        "github": github_connected,
        "notion": notion_connected,
        "slack": slack_connected,
        "all_connected": github_connected and notion_connected and slack_connected,
    }
