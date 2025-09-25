# Trading Backtest API Makefile

.PHONY: help build up down restart logs shell test lint format clean migrate

# Default target
help:
	@echo "Available commands:"
	@echo "  build     - Build Docker images"
	@echo "  up        - Start all services"
	@echo "  down      - Stop all services"
	@echo "  restart   - Restart all services"
	@echo "  logs      - Show logs"
	@echo "  shell     - Open shell in API container"
	@echo "  test      - Run tests"
	@echo "  lint      - Run linting"
	@echo "  format    - Format code"
	@echo "  clean     - Clean up containers and volumes"
	@echo "  migrate   - Run database migrations"
	@echo "  seed      - Seed database with initial data"
	@echo "  test-cov  - Run tests with coverage"
	@echo "  notebook  - Start Jupyter notebook"
	@echo "  dev-setup - Set up development environment"

# Docker commands
build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-api:
	docker-compose logs -f api

logs-worker:
	docker-compose logs -f worker

logs-db:
	docker-compose logs -f postgres

shell:
	docker-compose exec app bash

shell-db:
	docker-compose exec postgres psql -U postgres -d trading_backtest

# Development commands
dev-setup:
	cp .env.example .env
	@echo "Please edit .env file with your configuration"
	@echo "Then run: make up"

test:
	docker-compose exec app pytest

test-cov:
	docker-compose exec app python scripts/run_tests.py coverage

test-local:
	pytest

seed:
	docker-compose exec app python scripts/seed_data.py

notebook:
	docker-compose exec app jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root

lint:
	docker-compose exec api flake8 app/
	docker-compose exec api mypy app/

lint-local:
	flake8 app/
	mypy app/

format:
	docker-compose exec api black app/
	docker-compose exec api isort app/

format-local:
	black app/
	isort app/

# Database commands
migrate:
	docker-compose exec app python scripts/run_migrations.py

migrate-create:
	docker-compose exec api alembic revision --autogenerate -m "$(MSG)"

migrate-downgrade:
	docker-compose exec api alembic downgrade -1

migrate-history:
	docker-compose exec api alembic history

migrate-current:
	docker-compose exec api alembic current

migrate-check:
	docker-compose exec api python scripts/migrate.py check

migrate-local:
	python scripts/migrate.py upgrade

migrate-create-local:
	python scripts/migrate.py create "$(MSG)"

db-reset:
	docker-compose down -v
	docker-compose up -d postgres
	sleep 5
	docker-compose up -d

# Monitoring commands
flower:
	@echo "Flower is available at http://localhost:5555"
	@echo "Use Ctrl+C to stop"

metrics:
	@echo "Metrics are available at http://localhost:8000/metrics"

health:
	curl -f http://localhost:8000/health || echo "API is not healthy"

# Cleanup commands
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

clean-all:
	docker-compose down -v --remove-orphans
	docker system prune -af
	docker volume prune -f

# Production commands
prod-build:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml build

prod-up:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

prod-down:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml down

# Backup commands
backup-db:
	docker-compose exec postgres pg_dump -U postgres trading_backtest > backup_$(shell date +%Y%m%d_%H%M%S).sql

restore-db:
	@echo "Usage: make restore-db FILE=backup_file.sql"
	docker-compose exec -T postgres psql -U postgres trading_backtest < $(FILE)

# Install local dependencies
install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements.txt
	pip install pytest pytest-asyncio pytest-cov black isort flake8 mypy

# Quick start for new developers
quick-start: dev-setup up migrate
	@echo "🚀 Trading Backtest API is ready!"
	@echo "📖 API Documentation: http://localhost:8000/docs"
	@echo "🌸 Flower Monitor: http://localhost:5555"
	@echo "💾 Database: postgresql://postgres:postgres123@localhost:5432/trading_backtest"
	@echo "🔴 Redis: redis://localhost:6379"

# Status check
status:
	@echo "=== Service Status ==="
	docker-compose ps
	@echo ""
	@echo "=== Health Checks ==="
	@curl -s http://localhost:8000/health | python -m json.tool || echo "❌ API not responding"
	@echo ""
	@echo "=== Database Connection ==="
	@docker-compose exec postgres pg_isready -U postgres || echo "❌ Database not ready"
	@echo ""
	@echo "=== Redis Connection ==="
	@docker-compose exec redis redis-cli ping || echo "❌ Redis not ready"
