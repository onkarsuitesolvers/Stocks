# SwingScan — AI Swing Trading Scanner & Pattern Recognition Platform

A production-grade platform that scans an entire exchange every day, detects
technical chart patterns, trend changes, support/resistance, breakouts, and
reversals, then generates an AI explanation of why each candidate qualifies as
a high-probability swing trade.

This repository is currently at **planning stage**. Per the project brief, no
implementation code is written until the seven planning artifacts below are
reviewed and approved.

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

## Next Steps

1. Review the seven planning documents.
2. Approve or annotate changes.
3. Implementation begins with **Phase 0** (repo + tooling + CI) per the roadmap, one module at a time, with tests.

## Branch

Development for this branch happens on `claude/swing-trading-scanner-platform-9rvq1n`.

## License

To be decided prior to Phase 0.
