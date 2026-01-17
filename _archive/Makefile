.PHONY: help install dev test lint format clean docker-build docker-up docker-down

help:
	@echo "AutoCoder V2.0 - Makefile Commands"
	@echo ""
	@echo "Development:"
	@echo "  make install     - Install dependencies"
	@echo "  make dev         - Run in development mode"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linters"
	@echo "  make format      - Format code"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build - Build Docker images"
	@echo "  make docker-up    - Start Docker containers"
	@echo "  make docker-down  - Stop Docker containers"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean       - Clean build artifacts"

install:
	pip install -e ".[dev]"
	playwright install

dev:
	uvicorn autocoder.server.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v --cov=autocoder --cov-report=html --cov-report=term

lint:
	ruff check src/
	mypy src/

format:
	black src/ tests/
	ruff check --fix src/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/ dist/ .pytest_cache/ .coverage htmlcov/ .mypy_cache/ .ruff_cache/

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

setup-ollama:
	@echo "Pulling Ollama models..."
	ollama pull qwen2.5-coder:7b
	ollama pull deepseek-coder:6.7b
	ollama pull codellama:7b

migrate:
	alembic upgrade head

migrate-create:
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"
