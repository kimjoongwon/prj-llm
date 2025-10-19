.PHONY: help install dev start test lint format clean build run push

# 기본 도움말
help:
	@echo "Available commands:"
	@echo "  make install        - Install dependencies"
	@echo "  make dev            - Run development server with hot reload"
	@echo "  make start          - Run production server"
	@echo "  make test           - Run tests"
	@echo "  make lint           - Run linter"
	@echo "  make format         - Format code"
	@echo "  make clean          - Clean build artifacts"
	@echo "  make build          - Build podman image"
	@echo "  make run            - Run podman container"
	@echo "  make push           - Push image to registry"

# 의존성 설치
install:
	pip install -r requirements.txt

# 개발 서버 실행 (Hot Reload)
dev:
	uvicorn src.app.main:app --reload --host 0.0.0.0 --port 8000

# 프로덕션 서버 실행
start:
	python run.py

# 테스트 실행
test:
	pytest

# 린팅
lint:
	ruff check src/

# 코드 포맷팅
format:
	black src/

# 빌드 아티팩트 정리
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf dist/ build/ .pytest_cache/ .ruff_cache/

# Podman 이미지 빌드 (docker format for HEALTHCHECK support)
build:
	podman build -t plate-server:latest -f Dockerfile .

# Podman 컨테이너 실행
run:
	podman run -d -p 8000:8000 --name plate-server plate-server:latest

# 컨테이너 중지 및 삭제
stop:
	podman stop plate-server || true
	podman rm plate-server || true

# 이미지를 Harbor 레지스트리에 푸시
push: build
	@echo "Tagging image..."
	podman tag plate-server:latest harbor.cocdev.co.kr/stg-llm/server:latest
	@echo "Pushing to Harbor registry..."
	podman push harbor.cocdev.co.kr/stg-llm/server:latest
	@echo "✅ Push completed!"
# 로컬 테스트 (빌드 + 실행 + 헬스체크)
local-test: build
	@echo "Starting container..."
	podman run -d -p 8000:8000 --name plate-test plate-server:latest
	@echo "Waiting for server to start..."
	@sleep 5
	@echo "Testing health endpoint..."
	curl -f http://localhost:8000/health || (podman logs plate-test && exit 1)
	@echo "✅ Health check passed!"
	@echo "Logs:"
	podman logs plate-test
	@echo "Cleaning up..."
	podman stop plate-test
	podman rm plate-test
