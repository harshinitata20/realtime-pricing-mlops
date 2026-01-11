.PHONY: help setup install test lint format clean data train api dashboard docker-build docker-run mlflow

help:
	@echo "PriceSurge-X - Production Dynamic Pricing System"
	@echo ""
	@echo "Available commands:"
	@echo "  make setup          - Setup project environment"
	@echo "  make install        - Install dependencies"
	@echo "  make data           - Run data ingestion pipeline"
	@echo "  make validate       - Run data validation"
	@echo "  make features       - Generate features"
	@echo "  make train          - Train pricing models"
	@echo "  make api            - Start FastAPI service"
	@echo "  make dashboard      - Start Streamlit dashboard"
	@echo "  make mlflow         - Start MLflow UI"
	@echo "  make test           - Run all tests"
	@echo "  make lint           - Run linting"
	@echo "  make format         - Format code"
	@echo "  make docker-build   - Build Docker images"
	@echo "  make docker-run     - Run Docker containers"
	@echo "  make clean          - Clean generated files"

setup:
	python -m venv venv
	@echo "Virtual environment created. Activate with: venv\Scripts\activate (Windows)"

install:
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -e .

data:
	python -m src.pipelines.ingestion

validate:
	python -m src.pipelines.validation

features:
	python -m src.pipelines.feature_engineering

train:
	python -m src.pipelines.training

api:
	uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

dashboard:
	streamlit run streamlit_app/app.py --server.port 8501

mlflow:
	mlflow ui --host 0.0.0.0 --port 5000

test:
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/ streamlit_app/
	isort src/ tests/ streamlit_app/

docker-build:
	docker build -f docker/Dockerfile.api -t pricesurge-x-api:latest .
	docker build -f docker/Dockerfile.dashboard -t pricesurge-x-dashboard:latest .

docker-run:
	docker-compose up -d

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info

all: install data validate features train
