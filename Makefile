# SwingScan — developer task runner.
# Backend uses uv; frontend uses npm. Docker Compose spins up the full dev stack.

.DEFAULT_GOAL := help
SHELL := /bin/bash
BACKEND := backend
FRONTEND := frontend

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Environment setup
# ---------------------------------------------------------------------------

.PHONY: install
install: install-backend install-frontend ## Install all dependencies

.PHONY: install-backend
install-backend: ## Install backend deps (uv)
	cd $(BACKEND) && uv venv && uv pip install -e ".[dev]"

.PHONY: install-frontend
install-frontend: ## Install frontend deps (npm)
	cd $(FRONTEND) && npm install

# ---------------------------------------------------------------------------
# Dev stack
# ---------------------------------------------------------------------------

.PHONY: up
up: ## Start the full dev stack (docker compose)
	docker compose up --build

.PHONY: up-detached
up-detached: ## Start the dev stack in the background
	docker compose up --build -d

.PHONY: down
down: ## Stop the dev stack
	docker compose down

.PHONY: logs
logs: ## Tail dev stack logs
	docker compose logs -f

.PHONY: serve-backend
serve-backend: ## Run the API locally (no docker)
	cd $(BACKEND) && uv run swingscan serve --reload

.PHONY: serve-frontend
serve-frontend: ## Run the frontend locally (no docker)
	cd $(FRONTEND) && npm run dev

# ---------------------------------------------------------------------------
# Quality gates
# ---------------------------------------------------------------------------

.PHONY: lint
lint: lint-backend lint-frontend ## Lint everything

.PHONY: lint-backend
lint-backend: ## Lint backend (ruff)
	cd $(BACKEND) && uv run ruff check . && uv run ruff format --check .

.PHONY: lint-frontend
lint-frontend: ## Lint frontend (eslint + prettier)
	cd $(FRONTEND) && npm run lint && npm run format:check

.PHONY: typecheck
typecheck: ## Type-check everything
	cd $(BACKEND) && uv run mypy
	cd $(FRONTEND) && npm run typecheck

.PHONY: fmt
fmt: ## Auto-format everything
	cd $(BACKEND) && uv run ruff format . && uv run ruff check --fix .
	cd $(FRONTEND) && npm run format

.PHONY: test
test: test-backend test-frontend ## Run all tests

.PHONY: test-backend
test-backend: ## Run backend tests
	cd $(BACKEND) && uv run pytest

.PHONY: test-frontend
test-frontend: ## Run frontend unit tests
	cd $(FRONTEND) && npm run test

.PHONY: build-frontend
build-frontend: ## Production build of the frontend
	cd $(FRONTEND) && npm run build

.PHONY: check
check: lint typecheck test ## Run the full CI gate locally

# ---------------------------------------------------------------------------
# Database (Phase 1+)
# ---------------------------------------------------------------------------

.PHONY: migrate
migrate: ## Apply DB migrations (alembic — available Phase 1+)
	cd $(BACKEND) && uv run alembic upgrade head

.PHONY: seed
seed: ## Seed the symbol universe (Phase 1+)
	cd $(BACKEND) && uv run swingscan seed universe --exchange NSE
