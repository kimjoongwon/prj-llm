from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="Plate Automation API",
    description="Notion → GitHub → Slack 자동화 워크플로우 API",
    version="1.0.0"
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
from .api import langchain, auth, ui, workflow

# OAuth 인증 라우터
app.include_router(auth.router)

# UI 라우터 (가장 먼저 등록하여 루트 경로 처리)
app.include_router(ui.router)

# Workflow API 라우터
app.include_router(workflow.router)

# LangChain API 라우터
app.include_router(langchain.router)
