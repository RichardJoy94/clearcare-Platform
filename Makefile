.PHONY: help up down logs restart clean seed migrate test

# Default target
help:
	@echo "ClearCare Platform - Development Commands"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@echo "  up          - Start all services (docker compose up)"
	@echo "  dev         - Start API and frontend for development"
	@echo "  down        - Stop all services"
	@echo "  logs        - Tail logs from all services"
	@echo "  logs-api    - Tail API logs only"
	@echo "  logs-fe     - Tail frontend logs only"
	@echo "  restart     - Restart all services"
	@echo "  clean       - Stop services and remove volumes"
	@echo "  seed        - Seed database with sample data"
	@echo "  migrate     - Run database migrations"
	@echo "  shell-api   - Open shell in API container"
	@echo "  shell-db    - Open psql shell in database"
	@echo "  test        - Run API tests"
	@echo "  test-rls    - Test Row-Level Security"
	@echo "  test-connections - Test database connections"
	@echo "  reset-db    - Reset database (clean slate)"
	@echo "  dev-reset   - Reset DB and seed demo tenant (uses app.scripts.dev_db)"
	@echo "  smoke       - Run tenant admin smoke test"
	@echo "  health      - Check API health"

# Start all services
up:
	docker compose up --build -d
	@echo ""
	@echo "✓ Services started!"
	@echo "  API:      http://localhost:8000"
	@echo "  Frontend: http://localhost:3000"
	@echo "  MinIO UI: http://localhost:9001 (minioadmin/minioadmin)"
	@echo ""
	@echo "Run 'make logs' to view logs"

# Start API and frontend for development
dev:
	docker compose up -d api frontend
	@echo ""
	@echo "✓ Development services started!"
	@echo "  API:      http://localhost:8000"
	@echo "  Frontend: http://localhost:3000"
	@echo ""
	@echo "Run 'make logs' to view logs"

# Stop all services
down:
	docker compose down

# View logs
logs:
	docker compose logs -f

logs-api:
	docker compose logs -f api

logs-fe:
	docker compose logs -f frontend

# Restart services
restart:
	docker compose restart

# Clean everything
clean:
	docker compose down -v
	@echo "✓ Services stopped and volumes removed"

# Seed database
seed:
	docker compose exec api python scripts/seed.py

# Run migrations (using owner connection)
migrate:
	docker compose exec api alembic upgrade head

# Reset database (clean slate for development)
reset-db:
	docker compose down -v
	docker compose up -d db
	docker compose up api

dev-reset:
	docker compose down -v
	docker compose up -d db
	@echo "Waiting for database to accept connections..."
	@until docker compose exec db pg_isready -U postgres -d clearcare >/dev/null 2>&1; do \
		echo "  • waiting for Postgres..."; \
		sleep 2; \
	done
	docker compose up -d api
	@echo "Waiting for API container to become ready..."
	@until docker compose exec api python -c "print('ready')" >/dev/null 2>&1; do \
		echo "  • waiting for api service..."; \
		sleep 2; \
	done
	@echo "Running database migrations..."
	docker compose exec api alembic upgrade head
	@echo "Installing dev extensions and RLS policies..."
	docker compose exec api python -m app.scripts.dev_db install-dev-policies
	@echo "Seeding QA demo tenant..."
	docker compose exec api python -m app.scripts.dev_db seed-default-tenant --name "QA Clinic" --slug "qa-clinic"

smoke:
	bash scripts/smoke.sh

# Open API shell
shell-api:
	docker compose exec api /bin/sh

# Open database shell
shell-db:
	docker compose exec db psql -U postgres clearcare

# Run tests
test:
	docker compose exec api pytest

# Test RLS
test-rls:
	docker compose exec api python scripts/test_rls.py

# Test database connections
test-connections:
	docker compose exec api python -m app.scripts.test_connections

# Check health
health:
	@echo "Checking API health..."
	@curl -s http://localhost:8000/healthz | python -m json.tool

