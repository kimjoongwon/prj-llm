from typing import Optional
from fastapi.responses import HTMLResponse
from fastapi import Request, Form
from .api import langchain, auth, ui, workflow
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .services.automation.notion_watcher import create_notion_watcher, get_notion_watcher, stop_notion_watcher
from .core.encryption import decrypt_token

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 스케줄러 인스턴스
scheduler = AsyncIOScheduler()


def scheduled_notion_check():
    """스케줄러에서 호출되는 Notion 감시 함수"""
    watcher = get_notion_watcher()
    if watcher:
        try:
            result = watcher.check_and_process()
            if result.get("new_tasks_count", 0) > 0:
                logger.info(f"🚀 {result['new_tasks_count']}개 Task 처리 완료")
        except Exception as e:
            logger.error(f"Notion 감시 오류: {str(e)}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 시작/종료 시 스케줄러 관리"""
    # 시작 시 - 스케줄러 초기화 (아직 job은 추가하지 않음)
    logger.info("ℹ️ 애플리케이션 시작 - Notion Watcher는 UI에서 설정하세요")

    yield  # 애플리케이션 실행

    # 종료 시
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("🛑 스케줄러 종료됨")


app = FastAPI(
    title="Plate Automation API",
    description="Notion → GitHub → Slack 자동화 워크플로우 API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 서빙
app.mount("/static", StaticFiles(directory="src/app/static"), name="static")


@app.get("/api")
async def api_root():
    """API 루트 엔드포인트"""
    return {
        "message": "Welcome to Plate Automation API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "ui": ["/dashboard", "/settings", "/workflow"],
            "auth": ["/auth/github", "/auth/notion", "/auth/slack"],
            "api": ["/api/workflow/execute", "/api/workflow/history"],
        }
    }


@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "healthy"}


# 라우터 등록

# OAuth 인증 라우터
app.include_router(auth.router)

# UI 라우터 (가장 먼저 등록하여 루트 경로 처리)
app.include_router(ui.router)

# Workflow API 라우터
app.include_router(workflow.router)

# LangChain API 라우터
app.include_router(langchain.router)


# ===== Notion Watcher API =====


@app.get("/api/watcher/status", response_class=HTMLResponse)
async def get_watcher_status():
    """Notion Watcher 상태 조회 (HTML 응답)"""
    watcher = get_notion_watcher()

    if not watcher:
        return HTMLResponse(content="""
        <div class="text-sm text-gray-500">
            <div class="flex items-center justify-between mb-3">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                    ⏸️ 대기 중
                </span>
            </div>
            <p class="mt-2 text-gray-600">👆 위에서 <strong>[▶️ 감시 시작]</strong> 버튼을 클릭하면 자동 감시가 시작됩니다.</p>
        </div>
        """)

    status = watcher.get_status()
    is_running = status.get('is_running', False)

    if is_running:
        badge = '<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 animate-pulse">▶️ 감시 중</span>'
    else:
        badge = '<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">⏸️ 일시정지</span>'

    logs_html = ""
    execution_log = status.get('execution_log', [])
    if execution_log:
        logs_html = '<div class="mt-4"><h5 class="text-sm font-medium text-gray-700 mb-2">최근 자동 실행 기록</h5><div class="space-y-2">'
        for log in reversed(execution_log):
            success_icon = "✅" if log.get('success') else "❌"
            success_class = "bg-green-50 border-green-200" if log.get(
                'success') else "bg-red-50 border-red-200"
            logs_html += f"""
            <div class="border rounded p-3 {success_class}">
                <div class="flex items-center justify-between">
                    <span class="font-medium">{success_icon} {log.get('task_title', 'Unknown')}</span>
                    <span class="text-xs text-gray-500">{log.get('executed_at', '')[:19]}</span>
                </div>
                <p class="text-sm text-gray-600 mt-1">{log.get('message', '')}</p>
            </div>
            """
        logs_html += '</div></div>'
    else:
        logs_html = '<p class="text-sm text-gray-500 mt-3">아직 자동 실행 기록이 없습니다.</p>'

    db_id = status.get('database_id', '')
    db_display = f"{db_id[:12]}..." if len(db_id) > 12 else db_id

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
                <p class="text-xs font-medium text-gray-700 truncate" title="{db_id}">
                    {db_display}
                </p>
                <p class="text-xs text-gray-500">Database ID</p>
            </div>
        </div>
        
        {f'<p class="text-xs text-gray-400 mt-3">마지막 확인: {status.get("last_check_time", "")[:19]}</p>' if status.get('last_check_time') else ''}
        
        {logs_html}
    </div>
    """)


@app.post("/api/watcher/start", response_class=HTMLResponse)
async def start_watcher(
    request: Request,
    database_id: str = Form(...),
    detect_mode: str = Form("new_row"),
    status_field: str = Form("Status"),
    new_status_value: str = Form("시작 전"),
    default_repository: str = Form(""),
    default_assignee: str = Form(""),
    poll_interval: int = Form(60)
):
    """
    Notion Watcher 시작 (HTML 응답)
    """
    # 쿠키에서 토큰 가져오기
    notion_token = request.cookies.get("notion_token", "")
    github_token = request.cookies.get("github_token", "")
    slack_token = request.cookies.get("slack_bot_token", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    # 토큰 복호화
    if notion_token:
        try:
            notion_token = decrypt_token(notion_token)
        except:
            pass
    if github_token:
        try:
            github_token = decrypt_token(github_token)
        except:
            pass
    if slack_token:
        try:
            slack_token = decrypt_token(slack_token)
        except:
            pass

    # 필수 토큰 확인
    missing_tokens = []
    if not notion_token:
        missing_tokens.append("Notion")
    if not github_token:
        missing_tokens.append("GitHub")
    if not slack_token:
        missing_tokens.append("Slack")
    if not openai_key:
        missing_tokens.append("OpenAI API Key")

    if missing_tokens:
        return HTMLResponse(content=f"""
        <div class="bg-red-50 border border-red-200 text-red-800 rounded-lg p-4 fade-in">
            <div class="flex items-center">
                <span class="text-xl mr-2">❌</span>
                <div>
                    <p class="font-medium">누락된 토큰: {', '.join(missing_tokens)}</p>
                    <p class="text-sm mt-1">먼저 <a href="/settings" class="underline">설정 페이지</a>에서 OAuth 연동을 완료하세요.</p>
                </div>
            </div>
        </div>
        """)

    # 기존 Watcher 중지
    if get_notion_watcher():
        stop_notion_watcher()
        if scheduler.running:
            try:
                scheduler.remove_job("notion_watcher")
            except:
                pass

    # 새 Watcher 생성
    try:
        watcher = create_notion_watcher(
            notion_token=notion_token,
            github_token=github_token,
            slack_bot_token=slack_token,
            openai_api_key=openai_key,
            database_id=database_id,
            default_repository=default_repository,
            default_assignee=default_assignee,
            poll_interval=poll_interval,
            status_field=status_field,
            new_status_value=new_status_value,
            detect_mode=detect_mode
        )
        watcher.is_running = True

        # Database 메타정보 조회
        db_info = watcher.get_database_info()

        if not db_info.get("success"):
            # Database 연결 실패
            stop_notion_watcher()
            return HTMLResponse(content=f"""
            <div class="bg-red-50 border border-red-200 text-red-800 rounded-lg p-4 fade-in">
                <div class="flex items-start">
                    <span class="text-xl mr-2">❌</span>
                    <div>
                        <p class="font-medium">Database 연결 실패</p>
                        <p class="text-sm mt-1">{db_info.get('error', 'Unknown error')}</p>
                        <p class="text-xs mt-2 text-red-600">Database ID가 올바른지 확인하세요.</p>
                    </div>
                </div>
            </div>
            """)
        
        # ⭐ 핵심: 감시 시작 시 바로 초기 로드 수행!
        # 기존 row들을 미리 등록해서 이후 추가되는 row만 감지
        initial_result = watcher.check_and_process()
        initial_row_count = len(watcher.processed_tasks)

        # 필드 목록 HTML 생성
        fields_html = ""
        for field in db_info.get("fields", [])[:10]:  # 최대 10개만
            type_badge = {
                "title": "🏷️",
                "status": "🟢",
                "people": "👤",
                "rich_text": "📝",
                "url": "🔗",
                "date": "📅",
                "select": "📌",
                "multi_select": "🏷️",
            }.get(field["type"], "📎")
            fields_html += f'<span class="inline-block bg-gray-100 rounded px-2 py-1 text-xs mr-1 mb-1">{type_badge} {field["name"]}</span>'

        # 스케줄러 시작
        if not scheduler.running:
            scheduler.start()

        # Job 추가
        scheduler.add_job(
            scheduled_notion_check,
            trigger=IntervalTrigger(seconds=poll_interval),
            id="notion_watcher",
            name="Notion Task Watcher",
            replace_existing=True
        )

        logger.info(
            f"✅ Notion Watcher 시작됨! Database: {db_info.get('title', database_id[:8])}, 간격: {poll_interval}초")

        # 감지 모드 표시
        detect_mode_text = "🆕 새 row 추가 감지" if detect_mode == "new_row" else f"🏷️ [{status_field}] = \"{new_status_value}\""
        
        return HTMLResponse(content=f"""
        <div class="bg-green-50 border border-green-200 text-green-800 rounded-lg p-4 fade-in">
            <div class="flex items-start">
                <span class="text-xl mr-2">✅</span>
                <div class="flex-1">
                    <p class="font-medium">Notion Watcher가 시작되었습니다!</p>
                    
                    <div class="mt-3 p-3 bg-white rounded border border-green-100">
                        <p class="text-sm font-medium text-gray-800">📊 Database 정보</p>
                        <p class="text-sm mt-1"><strong>이름:</strong> {db_info.get('title', 'Untitled')}</p>
                        <p class="text-sm"><strong>ID:</strong> {database_id[:16]}...</p>
                        <p class="text-sm"><strong>필드 수:</strong> {db_info.get('field_count', 0)}개</p>
                        <p class="text-sm"><strong>감지 모드:</strong> {detect_mode_text}</p>
                        <div class="mt-2">
                            <p class="text-xs text-gray-600 mb-1">필드 목록:</p>
                            {fields_html}
                        </div>
                    </div>
                    
                    <div class="mt-3 p-3 bg-blue-50 rounded border border-blue-200">
                        <p class="text-sm font-medium text-blue-800">📝 초기 로드 완료</p>
                        <p class="text-sm text-blue-700">기존 row <strong>{initial_row_count}개</strong>를 등록했습니다.</p>
                        <p class="text-sm text-blue-700">✨ <strong>이제부터 새로 추가되는 row만 감지</strong>합니다!</p>
                    </div>
                    
                    <p class="text-sm mt-3">⏰ 폴링 간격: <strong>{poll_interval}초</strong></p>
                </div>
            </div>
        </div>
        """)

    except Exception as e:
        logger.error(f"Watcher 시작 실패: {str(e)}")
        return HTMLResponse(content=f"""
        <div class="bg-red-50 border border-red-200 text-red-800 rounded-lg p-4 fade-in">
            <div class="flex items-center">
                <span class="text-xl mr-2">❌</span>
                <p>Watcher 시작 실패: {str(e)}</p>
            </div>
        </div>
        """)


@app.post("/api/watcher/stop", response_class=HTMLResponse)
async def stop_watcher():
    """Notion Watcher 중지 (HTML 응답)"""
    watcher = get_notion_watcher()
    if watcher:
        stop_notion_watcher()
        if scheduler.running:
            try:
                scheduler.remove_job("notion_watcher")
            except:
                pass

        logger.info("🛑 Notion Watcher 중지됨")
        return HTMLResponse(content="""
        <div class="bg-yellow-50 border border-yellow-200 text-yellow-800 rounded-lg p-4 fade-in">
            <div class="flex items-center">
                <span class="text-xl mr-2">⏸️</span>
                <p>Notion Watcher가 중지되었습니다.</p>
            </div>
        </div>
        """)

    return HTMLResponse(content="""
    <div class="bg-gray-50 border border-gray-200 text-gray-800 rounded-lg p-4 fade-in">
        <div class="flex items-center">
            <span class="text-xl mr-2">ℹ️</span>
            <p>실행 중인 Watcher가 없습니다.</p>
        </div>
    </div>
    """)


@app.post("/api/watcher/check", response_class=HTMLResponse)
async def trigger_watcher_check():
    """Notion Watcher 수동 실행 (HTML 응답)"""
    watcher = get_notion_watcher()
    if watcher:
        result = watcher.check_and_process()

        new_tasks = result.get('new_tasks_count', 0)
        processed = result.get('processed', [])

        if new_tasks == 0:
            return HTMLResponse(content="""
            <div class="bg-blue-50 border border-blue-200 text-blue-800 rounded-lg p-4 fade-in">
                <div class="flex items-center">
                    <span class="text-xl mr-2">🔍</span>
                    <p>확인 완료! 새로운 Task가 없습니다.</p>
                </div>
            </div>
            """)
        else:
            # 처리 결과 HTML - 상세 에러 포함
            results_html = ""
            for p in processed:
                task_title = p.get('task_title', 'Unknown')
                success = p.get('success', False)
                message = p.get('message', '')
                steps = p.get('steps', [])
                
                if success:
                    results_html += f"""
                    <div class="bg-green-50 border border-green-200 rounded-lg p-3 mb-2">
                        <div class="flex items-center">
                            <span class="text-lg mr-2">✅</span>
                            <span class="font-medium">{task_title}</span>
                        </div>
                        <p class="text-sm text-green-700 mt-1">{message}</p>
                    </div>
                    """
                else:
                    # 실패한 단계 상세 표시
                    steps_html = ""
                    for step in steps:
                        step_name = step.get('name', '')
                        step_status = step.get('status', '')
                        step_msg = step.get('message', '')
                        step_detail = step.get('detail', '')
                        
                        if step_status == 'success':
                            steps_html += f"""
                            <div class="flex items-start py-1">
                                <span class="text-green-500 mr-2">✅</span>
                                <span class="text-sm text-gray-700">{step_name}: {step_msg}</span>
                            </div>
                            """
                        elif step_status == 'error':
                            steps_html += f"""
                            <div class="flex items-start py-1">
                                <span class="text-red-500 mr-2">❌</span>
                                <div>
                                    <span class="text-sm font-medium text-red-700">{step_name}</span>
                                    <p class="text-sm text-red-600">{step_msg}</p>
                                    {f'<p class="text-xs text-red-500 mt-1">💡 {step_detail}</p>' if step_detail else ''}
                                </div>
                            </div>
                            """
                    
                    results_html += f"""
                    <div class="bg-red-50 border border-red-200 rounded-lg p-3 mb-2">
                        <div class="flex items-center">
                            <span class="text-lg mr-2">❌</span>
                            <span class="font-medium text-red-800">{task_title}</span>
                        </div>
                        <p class="text-sm text-red-700 mt-1">{message}</p>
                        <div class="mt-2 pl-2 border-l-2 border-red-200">
                            {steps_html}
                        </div>
                    </div>
                    """
            
            # 전체 성공/실패 수 계산
            success_count = sum(1 for p in processed if p.get('success'))
            fail_count = len(processed) - success_count
            
            if fail_count > 0:
                bg_class = "bg-yellow-50 border-yellow-200"
                text_class = "text-yellow-800"
                icon = "⚠️"
                summary = f"{new_tasks}개 중 {success_count}개 성공, {fail_count}개 실패"
            else:
                bg_class = "bg-green-50 border-green-200"
                text_class = "text-green-800"
                icon = "🚀"
                summary = f"{new_tasks}개의 새 Task를 성공적으로 처리했습니다!"

            return HTMLResponse(content=f"""
            <div class="{bg_class} border rounded-lg p-4 fade-in">
                <div class="flex items-start">
                    <span class="text-xl mr-2">{icon}</span>
                    <div class="flex-1">
                        <p class="font-medium {text_class}">{summary}</p>
                        <div class="mt-3 space-y-2">
                            {results_html}
                        </div>
                    </div>
                </div>
            </div>
            """)

    return HTMLResponse(content="""
    <div class="bg-yellow-50 border border-yellow-200 text-yellow-800 rounded-lg p-4 fade-in">
        <div class="flex items-center">
            <span class="text-xl mr-2">ℹ️</span>
            <p>먼저 <strong>[▶️ 감시 시작]</strong> 버튼을 클릭하여 Watcher를 시작하세요.</p>
        </div>
    </div>
    """)
