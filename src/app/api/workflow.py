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
from ..services.automation.notion_watcher import get_notion_watcher, create_notion_watcher, stop_notion_watcher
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

        # 워크플로우 단계별 실행
        result = agent.execute_workflow_steps(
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
            "steps": result.get("steps", []),
            "branch_url": result.get("branch_url"),
            "timestamp": datetime.now().isoformat(),
        }
        execution_history.insert(0, execution_record)  # 최신순

        # 단계별 결과 HTML 생성
        steps = result.get('steps', [])
        steps_html = ""
        for step in steps:
            if step['status'] == 'success':
                icon = "✅"
                status_class = "bg-green-100 text-green-800 border-green-200"
                status_text = "성공"
            elif step['status'] == 'error':
                icon = "❌"
                status_class = "bg-red-100 text-red-800 border-red-200"
                status_text = "실패"
            else:
                icon = "⏳"
                status_class = "bg-yellow-100 text-yellow-800 border-yellow-200"
                status_text = "진행 중"
            
            steps_html += f"""
            <div class="border rounded-lg p-4 {status_class} mb-3">
                <div class="flex items-center justify-between">
                    <div class="flex items-center">
                        <span class="text-xl mr-3">{icon}</span>
                        <div>
                            <h4 class="font-medium">{step['name']}</h4>
                            <p class="text-sm mt-1">{step['message']}</p>
                        </div>
                    </div>
                    <span class="text-sm font-medium">{status_text}</span>
                </div>
                {f'<p class="text-xs mt-2 opacity-75">{step["detail"]}</p>' if step.get('detail') else ''}
            </div>
            """

        # 성공/실패 메시지 HTML
        if result.get("success"):
            return HTMLResponse(content=f"""
            <div class="fade-in">
                <div class="message-success mb-4">
                    <h4 class="font-bold text-lg">✅ 워크플로우 실행 성공!</h4>
                    <p class="mt-2">{result.get('message', '')}</p>
                </div>
                
                <h5 class="font-medium text-gray-700 mb-3">단계별 실행 결과</h5>
                {steps_html}
                
                <div class="mt-4 p-4 bg-gray-50 rounded-lg">
                    <p class="text-sm"><strong>Branch:</strong> {result.get('branch_name', '')}</p>
                    <p class="text-sm mt-1"><strong>URL:</strong> <a href="{result.get('branch_url', '')}" target="_blank" class="text-blue-600 hover:underline">{result.get('branch_url', '')}</a></p>
                </div>
            </div>
            """)
        else:
            return HTMLResponse(content=f"""
            <div class="fade-in">
                <div class="message-error mb-4">
                    <h4 class="font-bold text-lg">⚠️ 워크플로우 실행 실패</h4>
                    <p class="mt-2">{result.get('message', '')}</p>
                </div>
                
                <h5 class="font-medium text-gray-700 mb-3">단계별 실행 결과</h5>
                {steps_html}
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


# ===== Notion Watcher HTML 응답 =====

@router.get("/watcher/status-html", response_class=HTMLResponse)
async def get_watcher_status_html():
    """
    Watcher 상태를 HTML로 반환 (HTMX용)
    """
    watcher = get_notion_watcher()
    
    if not watcher:
        return HTMLResponse(content="""
        <div class="text-sm text-gray-500">
            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                ⏸️ 바활성화
            </span>
            <p class="mt-2">Notion Watcher가 설정되지 않았습니다. 위에서 설정하세요.</p>
        </div>
        """)
    
    status = watcher.get_status()
    is_running = status.get('is_running', False)
    
    # 상태 배지
    if is_running:
        badge = '<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 animate-pulse">▶️ 감시 중</span>'
    else:
        badge = '<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">⏸️ 일시정지</span>'
    
    # 실행 로그 HTML
    logs_html = ""
    execution_log = status.get('execution_log', [])
    if execution_log:
        logs_html = '<div class="mt-4"><h5 class="text-sm font-medium text-gray-700 mb-2">최근 실행 기록</h5><div class="space-y-2">'
        for log in reversed(execution_log):
            success_icon = "✅" if log.get('success') else "❌"
            success_class = "bg-green-50 border-green-200" if log.get('success') else "bg-red-50 border-red-200"
            logs_html += f"""
            <div class="border rounded p-3 {success_class}">
                <div class="flex items-center justify-between">
                    <span class="font-medium">{success_icon} {log.get('task_title', 'Unknown')}</span>
                    <span class="text-xs text-gray-500">{log.get('executed_at', '')[:19]}</span>
                </div>
                <p class="text-sm text-gray-600 mt-1">{log.get('message', '')}</p>
                {f'<p class="text-xs text-gray-500">Branch: {log.get("branch_name", "")}</p>' if log.get('branch_name') else ''}
            </div>
            """
        logs_html += '</div></div>'
    else:
        logs_html = '<p class="text-sm text-gray-500 mt-3">아직 실행 기록이 없습니다.</p>'
    
    return HTMLResponse(content=f"""
    <div class="text-sm">
        <div class="flex items-center justify-between mb-3">
            {badge}
            <span class="text-gray-500">확인 횟수: {status.get('check_count', 0)}회</span>
        </div>
        
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
            <div class="bg-gray-50 rounded p-3">
                <p class="text-2xl font-bold text-indigo-600">{status.get('tasks_processed', 0)}</p>
                <p class="text-xs text-gray-500">처리된 Task</p>
            </div>
            <div class="bg-gray-50 rounded p-3">
                <p class="text-2xl font-bold text-green-600">{status.get('check_count', 0)}</p>
                <p class="text-xs text-gray-500">확인 횟수</p>
            </div>
            <div class="bg-gray-50 rounded p-3">
                <p class="text-lg font-medium text-gray-700">{status.get('poll_interval', 60)}초</p>
                <p class="text-xs text-gray-500">감시 간격</p>
            </div>
            <div class="bg-gray-50 rounded p-3">
                <p class="text-xs font-medium text-gray-700 truncate" title="{status.get('database_id', '')}">
                    {status.get('database_id', '')[:12]}...
                </p>
                <p class="text-xs text-gray-500">Database ID</p>
            </div>
        </div>
        
        {f'<p class="text-xs text-gray-400 mt-3">마지막 확인: {status.get("last_check_time", "")[:19] if status.get("last_check_time") else "없음"}</p>' if status.get('last_check_time') else ''}
        
        {logs_html}
    </div>
    """)


@router.post("/watcher/result", response_class=HTMLResponse)
async def get_watcher_result_html(
    success: bool,
    message: str
):
    """
    Watcher 작업 결과 HTML (시작/중지/확인)
    """
    if success:
        return HTMLResponse(content=f"""
        <div class="bg-green-50 border border-green-200 text-green-800 rounded-lg p-4 fade-in">
            <div class="flex items-center">
                <span class="text-xl mr-2">✅</span>
                <p>{message}</p>
            </div>
        </div>
        """)
    else:
        return HTMLResponse(content=f"""
        <div class="bg-red-50 border border-red-200 text-red-800 rounded-lg p-4 fade-in">
            <div class="flex items-center">
                <span class="text-xl mr-2">❌</span>
                <p>{message}</p>
            </div>
        </div>
        """)
