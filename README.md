# SwingScan — AI Swing Trading Scanner & Pattern Recognition Platform

A production-grade platform that scans an entire exchange every day, detects
technical chart patterns, trend changes, support/resistance, breakouts, and
reversals, then generates an AI explanation of why each candidate qualifies as
a high-probability swing trade.

The seven planning artifacts are complete, and **Phase 0 (Foundation)** of the
roadmap is implemented and verified: a runnable FastAPI backend, a Next.js
frontend shell, the Docker/CI/tooling scaffold, and passing test suites on both
sides.

## Quick Start

```bash
# Full stack via Docker (Postgres + Redis + API + frontend)
make up                     # http://localhost:3000  (API at :8000)

# Or run each side locally
make install                # backend (uv) + frontend (npm)
make serve-backend          # http://localhost:8000  — /docs for Swagger
make serve-frontend         # http://localhost:3000

# Quality gates (what CI runs)
make check                  # lint + typecheck + tests, both sides
```

See [`backend/README.md`](backend/README.md) and
[`frontend/README.md`](frontend/README.md) for per-service details.

Using a JetBrains IDE? Shared run configurations ship under
[`.run/`](.run) — see [`docs/running-in-webstorm.md`](docs/running-in-webstorm.md).

## Planning Artifacts

| # | Document | Purpose |
|---|----------|---------|
| 01 | [System Architecture](docs/01-system-architecture.md)         | Services, data flow, engine, scoring, AI, backtesting, ML, alerts, deployment. |
| 02 | [Database Schema](docs/02-database-schema.md)                 | Every table, index, hypertable, materialized view. |
| 03 | [API Design](docs/03-api-design.md)                            | REST + WebSocket endpoints, contracts, pagination, errors, versioning. |
| 04 | [Folder Structure](docs/04-folder-structure.md)                | Monorepo layout, module boundaries, drop-in scanner/provider rules. |
| 05 | [Pattern Detection Algorithms](docs/05-pattern-detection-algorithms.md) | Definitions, algorithms, confidence formulas, entry/stop/target logic for every scanner. |
| 06 | [UI Wireframes](docs/06-ui-wireframes.md)                      | Dashboard, scanner, symbol page, watchlist, portfolio, backtests, alerts, journal, settings, admin. |
| 07 | [Development Roadmap](docs/07-development-roadmap.md)          | Phased delivery plan with deliverables, exit criteria, and tests. |

## Technology Stack (summary)

**Backend:** Python · FastAPI · Pandas · Polars · NumPy · TA-Lib · Scikit-learn · LightGBM · OpenCV · Plotly · SQLAlchemy · Alembic · Celery · APScheduler · Redis · Postgres 16 + TimescaleDB.

**Frontend:** Next.js · React · TypeScript · TailwindCSS · TradingView Lightweight Charts · Plotly · Playwright.

**Infrastructure:** Docker · Docker Compose · GitHub Actions · Nginx · Prometheus · Grafana.

**Data providers:** Yahoo Finance · Alpha Vantage · Polygon · Twelve Data · Finnhub · NSE · BSE (all behind a common adapter interface so new providers drop in).

## Design Principles Baked Into the Plan

1. **Modularity first** — every scanner, provider, indicator, and channel is a drop-in module.
2. **Deterministic numerical core** — every signal is reproducible from `(git_sha, params_hash, snapshot_id)`.
3. **Async-first ingestion, batch-first computation** — I/O and CPU are cleanly separated.
4. **Explainable AI** — rule-based composite score is preserved; ML ranking augments, never overwrites.
5. **Zero silent failures** — every run records per-symbol per-scanner status and diagnostics.

## Status

- ✅ Planning artifacts (docs 01–07)
- ✅ **Phase 0 — Foundation**: monorepo, FastAPI app factory, config, structured
  logging, error taxonomy, health/metrics, CLI, frontend shell + theme, Docker
  Compose, CI, Makefile, pre-commit.
- ✅ **Phase 1 — Ingestion**: `OHLCVFrame`, provider registry + Synthetic/CSV/Yahoo
  adapters, split/dividend adjustment, data-quality checks.
- ✅ **Phase 2 — Indicators + TA**: full indicator suite + `IndicatorBundle`;
  swings, zigzag, level clustering, trendlines, Fibonacci.
- ✅ **Phase 3 — Scanner engine**: 19-scanner fleet, composite scoring, confluence,
  Tier-1 AI narrative, runner.
- ✅ **Risk**: sizing, ATR/structure/chandelier/trailing stops, R:R.
- ✅ **Phase 4 — API/CLI**: `/scan`, `/symbols`, `swingscan scan`.
- ✅ **Phase 7 — Backtesting**: event-driven engine + cost model + metric suite +
  `/backtests`.
- ✅ **Phase 8 — ML**: numpy logistic ranker + feature/labeler; attaches
  `ml_confidence`.
- ✅ **Phase 9 — Alerts**: filter DSL, throttle, dispatcher + channels.
- ✅ **Phase 10 — Multi-timeframe**: higher-timeframe confluence.
- ✅ **Persistence**: async SQLAlchemy models + repository.
- ✅ **Frontend**: Scanner + Backtests pages wired to the live API.

Backend: **151 tests**, ruff + mypy `--strict` clean. Frontend: typecheck + lint
+ unit tests + production build clean. The scanner, backtester, ML ranker, and
alerts all run offline via the deterministic synthetic provider.

Remaining roadmap items (auth/users/watchlists/portfolio UI, intraday scheduling,
full TradingView charts, Celery/APScheduler wiring, Alembic migrations,
notifications to email/SMS/Telegram) are scoped in
[`docs/07-development-roadmap.md`](docs/07-development-roadmap.md).

### Try it

```bash
cd backend && uv venv && uv pip install -e ".[dev]"
uv run swingscan scan RELIANCE --provider synthetic     # scan a symbol
uv run pytest                                            # 151 tests
uv run swingscan serve                                   # API at :8000
```

## Branch

Development for this branch happens on `claude/swing-trading-scanner-platform-9rvq1n`.

## License

To be decided prior to Phase 0.
