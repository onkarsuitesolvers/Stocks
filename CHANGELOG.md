# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project adheres
to semantic versioning once it reaches 1.0.

## [Unreleased]

### Added — Phase 0: Foundation
- Monorepo scaffold: `backend/` (FastAPI), `frontend/` (Next.js), `infra/`, `docs/`.
- Backend package `swingscan`:
  - Pydantic settings with nested config groups and flat aliases.
  - `structlog`-based structured logging (JSON in prod, console in dev) with
    request-context binding and a stdlib bridge.
  - Canonical error taxonomy and API error-envelope handlers.
  - FastAPI app factory with request-context middleware, CORS, Prometheus
    metrics, health/readiness/version routes, and a versioned `/api/v1` router.
  - Typer operational CLI (`version`, `config`, `serve`).
  - 48 unit + integration tests; ruff + mypy (strict) clean.
- Frontend app:
  - Next.js app-router shell (AppShell, Sidebar, TopBar), Tailwind theme tokens,
    no-flash light/dark theme system, typed API client, live backend-status card.
  - Vitest unit tests, Playwright e2e scaffold; typecheck + lint + build clean.
- Tooling: Docker Compose dev stack, backend/frontend Dockerfiles, GitHub Actions
  CI, Makefile, pre-commit, `.env.example`.

### Planning
- Seven planning documents under `docs/` (architecture, database schema, API
  design, folder structure, pattern-detection algorithms, UI wireframes,
  development roadmap).
