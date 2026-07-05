# 01 — System Architecture

## 1. Guiding Principles

1. **Modularity first.** Every scanner, every indicator, every data adapter is an independently-testable unit that plugs into a registry. New patterns should be addable without touching the engine.
2. **Deterministic core, replaceable edges.** Numerical logic (indicators, pattern detection, scoring, backtesting) is pure and deterministic. I/O — data providers, alert channels, ML models — sits behind adapters.
3. **Async-first ingestion, batch-first computation.** Data fetch and alert dispatch are async I/O. Scans and backtests are CPU-bound batch jobs distributed to workers.
4. **Two write-paths, one read-path.** Batch jobs write to Postgres; user actions write to Postgres; the API reads from Postgres with a Redis cache in front. No dual sources of truth.
5. **Zero silent failures.** Every scan job emits a run record with per-symbol status, per-scanner status, timing, and error diagnostics.
6. **Reproducibility.** Every signal is stamped with the git SHA of the scanner code, the parameter hash, and the data snapshot ID so any signal can be re-derived.

## 2. High-Level Component Diagram

```
                          ┌─────────────────────────────────────┐
                          │            Frontend (Next.js)       │
                          │  Dashboard · Charts · Watchlist ·   │
                          │  Portfolio · Scanner · Backtest UI  │
                          └────────────┬────────────────────────┘
                                       │ HTTPS / WSS
                                       ▼
                          ┌─────────────────────────────────────┐
                          │        API Gateway (FastAPI)        │
                          │  REST /api/v1 · WebSocket /ws       │
                          │  JWT auth · rate-limit · RBAC       │
                          └───┬──────────────┬──────────────┬───┘
                              │              │              │
                     read     │      read    │     write    │
                              ▼              ▼              ▼
                     ┌──────────────┐  ┌──────────┐   ┌──────────────┐
                     │  Postgres    │  │  Redis   │   │  Task Queue  │
                     │  (Timescale) │  │  cache + │   │  (Celery via │
                     │              │  │  pubsub  │   │  Redis)      │
                     └──────▲───────┘  └────▲─────┘   └──────┬───────┘
                            │               │                │
                            │ write         │ pubsub         │ dispatch
                            │               │                │
              ┌─────────────┴────────────────┴────────────────┴──────────┐
              │                     Worker Fleet                          │
              │  ┌────────────┐  ┌──────────────┐  ┌──────────────────┐  │
              │  │ Ingestion  │  │  Scanning    │  │ Backtest / ML    │  │
              │  │ workers    │  │  workers     │  │ workers          │  │
              │  └─────┬──────┘  └──────┬───────┘  └────────┬─────────┘  │
              └────────┼─────────────────┼───────────────────┼───────────┘
                       │                 │                   │
                       ▼                 ▼                   ▼
              ┌──────────────┐  ┌────────────────┐  ┌─────────────────┐
              │  Data        │  │  Indicator +   │  │  Alert          │
              │  Provider    │  │  Pattern +     │  │  Dispatcher     │
              │  Adapters    │  │  Scoring core  │  │  (email/SMS/    │
              │              │  │  (pure Python) │  │   telegram/wh)  │
              └──────┬───────┘  └────────────────┘  └─────────────────┘
                     │
                     ▼
          [Yahoo · Alpha Vantage · Polygon · Twelve Data ·
           Finnhub · NSE · BSE]

                          ┌─────────────────────────────────────┐
                          │        Scheduler (APScheduler)      │
                          │  daily EOD scan · intraday scan ·   │
                          │  data refresh · ML re-train         │
                          └─────────────────────────────────────┘
```

## 3. Service Inventory

| Service            | Language / Framework      | Responsibility                                                       | Scale unit          |
|--------------------|---------------------------|----------------------------------------------------------------------|---------------------|
| `api`              | FastAPI + Uvicorn         | REST + WebSocket. Auth, reads, user writes.                          | horizontal          |
| `scheduler`        | APScheduler in Python     | Cron-style enqueue of ingestion/scan/backtest/ML jobs.               | singleton (leader)  |
| `worker-ingest`    | Celery                    | Fetch OHLCV from providers, normalize, upsert.                       | horizontal          |
| `worker-scan`      | Celery                    | Run scanner registry per symbol, write results.                      | horizontal (CPU)    |
| `worker-backtest`  | Celery                    | Long-running backtests, walk-forward analysis.                       | horizontal (CPU)    |
| `worker-ml`        | Celery                    | Feature build, model train, inference batches.                       | horizontal (CPU)    |
| `worker-alerts`    | Celery                    | Fan out signals to alert channels.                                   | horizontal (I/O)    |
| `postgres`         | Postgres 16 + TimescaleDB | Relational + time-series storage.                                    | vertical + replica  |
| `redis`            | Redis 7                   | Celery broker, cache, WebSocket pub/sub.                             | vertical            |
| `frontend`         | Next.js                   | UI shell + SSR for public pages.                                     | horizontal          |
| `nginx`            | Nginx                     | TLS termination, reverse proxy, gzip, static.                        | horizontal          |

Local dev collapses these into `docker compose`. Production is a compose or Kubernetes deployment; the code makes no assumption about orchestrator beyond env-var configuration.

## 4. Data Flow — Daily EOD Cycle

The canonical happy path:

1. **17:30 exchange-local** (per-exchange, configurable). Scheduler enqueues `ingest.refresh_daily` for every symbol in the universe, sharded by provider quota.
2. **Ingestion workers** hit the provider adapter, receive OHLCV, validate (monotonic timestamps, non-negative volume, split/dividend adjustment), upsert into `ohlcv_daily`. Failures are recorded to `ingest_runs` per symbol with retry class.
3. On successful ingest, the worker emits `symbol.eod.ready` to Redis pubsub. A **fan-in aggregator** waits until either (a) N symbols ready or (b) T seconds elapsed, then enqueues one **scan job** batching those symbols.
4. **Scan workers** load a lookback window (~500 daily bars), compute the shared indicator bundle once, then iterate the scanner registry. Each scanner returns zero or more `Signal` objects.
5. Signals go through the **scoring engine** (multi-scanner composite), then the **AI recommendation engine** for a natural-language explanation.
6. Results write to `scan_runs`, `signals`, `signal_levels` (entry/SL/targets), `signal_patterns` (detected patterns), `signal_scores` (per-dimension scores).
7. **Alert dispatcher** subscribes to `signal.created` events, filters against each user's alert rules, and sends via email/SMS/Telegram/WhatsApp/webhook.
8. On completion the scan_run is marked `succeeded`; the API's cached "latest run" pointer flips.

## 5. Data Flow — Intraday Cycle (Optional)

When intraday scanning is enabled for a user's plan:

- Scheduler enqueues intraday ingest at configurable cadence (e.g. every 5m for 15m bars).
- Only the timeframes the user watches are computed to keep provider load bounded.
- The intraday path reuses the same scanner registry but with a `timeframe='15m'|'1h'|'4h'` context. Scanners that require confirmation on higher timeframes pull them from cache.

## 6. Multi-Timeframe Analysis Model

A `TimeframeStack` is passed to every scanner. It contains OHLCV frames for `1m/5m/15m/1h/4h/1d/1w/1M` (only the ones the scanner declares in its `required_timeframes`). Higher timeframes are always resampled from the lowest-available cached frame to guarantee alignment; we do **not** trust the provider to reconcile timeframes.

Overall multi-timeframe score is a weighted combination:
`score = 0.4·daily + 0.25·weekly + 0.15·monthly + 0.10·4h + 0.10·1h`
where each per-timeframe score is the scanner's own confidence output normalized to [0, 1]. Weights are configurable per scanner and per user preset.

## 7. Scanner Engine Architecture

Every scanner implements the `Scanner` protocol:

```python
class Scanner(Protocol):
    id: str
    category: ScannerCategory     # trend / reversal / pattern / candlestick / momentum / volume
    required_timeframes: list[Timeframe]
    lookback_bars: int
    parameters_schema: type[BaseModel]

    def detect(self, ctx: ScanContext) -> list[Signal]: ...
    def confidence(self, s: Signal, ctx: ScanContext) -> float: ...
    def levels(self, s: Signal, ctx: ScanContext) -> Levels: ...
```

`ScanContext` carries the pre-computed `IndicatorBundle` (RSI, MACD, EMAs, ADX, ATR, BB, VWAP, OBV, CMF, MFI, Supertrend, pivots, VP) so scanners never recompute. This is the single largest performance lever — indicators are computed once per symbol per run.

Scanners register via entry-point-style registration (`@register_scanner`) so a new file dropped into `scanners/` is picked up on next start; no engine edits.

## 8. Scoring Engine

Two levels:

1. **Signal score** — attached to each signal, dimensions: trend, momentum, pattern quality, volume, breakout strength, risk, reward. Weighted sum → 0-100.
2. **Composite stock score** — when multiple scanners fire on the same symbol on the same day, the composite score combines them with confluence bonuses (e.g. `bullish_engulfing + rsi_oversold + demand_zone_touch` gets a confluence multiplier).

Scoring weights are versioned; ML uplift (Section 12) modifies a `ml_uplift` field but does not overwrite the rule-based score, so the classical view remains explainable.

## 9. AI Recommendation Engine

Two-tier design:

- **Tier 1 — Template composer** (default, no external LLM). Deterministic natural-language rendering from the structured `Signal` payload using Jinja templates keyed by pattern. Always available, sub-millisecond, zero cost. Produces the entry rationale, risk narrative, and expected-holding-period language.
- **Tier 2 — LLM enrichment** (optional). If a user provides an Anthropic API key (Claude), a Claude call takes the Tier-1 draft and the structured signal as input and returns a richer, context-aware narrative. The LLM never invents numbers — it only paraphrases the structured payload. This is enforced by a post-generation validator that regex-matches numeric fields against the structured signal.

Model choice for Tier 2 defaults to a fast Claude model for cost/latency; user can override.

## 10. Risk Management Module

Pure, deterministic. Given a `Signal`, a user's account equity, and a risk-per-trade %, computes:

- Position size (shares)
- Rupee/dollar risk
- R:R ratio for each of Target 1/2/3
- ATR-based initial stop
- Trailing stop rule (parametric — Chandelier / ATR-multiple / structure-based)
- Max theoretical drawdown for the position

## 11. Backtesting Engine

- **Vectorized where possible** (Polars), event-driven where necessary (path-dependent exits).
- Every scanner is backtestable in isolation and as part of a composite strategy.
- **Walk-forward** by default: rolling training window, out-of-sample test window, no look-ahead.
- Costs modeled: commission, slippage (bps + ATR-scaled), impact for illiquid names, taxes (jurisdiction-aware for NSE/BSE STT).
- Metrics: win rate, avg R, profit factor, max DD, CAGR, Sharpe, Sortino, Calmar, expectancy, ulcer index, tail ratio.
- Output is written to `backtests` and `backtest_trades` and rendered by the UI as an equity curve, drawdown chart, trade table, and per-scanner attribution.

## 12. Machine Learning Layer

Purpose: rank the day's signal list so the highest-quality setups float to the top and the false positives sink.

- **Feature set:** rule-based scanner outputs, indicator snapshots, market regime tags (VIX bucket, breadth), sector strength, historic hit-rate of the exact scanner on the exact symbol, calendar features.
- **Label:** 5-day, 10-day, and 20-day forward returns bucketed into hit/miss vs. the signal's own target.
- **Model:** gradient boosting (LightGBM) for the ranking head; kept small and CPU-only. Feature store lives in Postgres; models version-controlled with MLflow-style local artifacts.
- **Retraining:** monthly walk-forward. Every prediction records the model version.
- **Use:** produces a `ml_confidence` field and a `ml_rank` within the day's cohort. Never overrides rule-based logic; only reorders.

## 13. Alerting Layer

- Alert rules live in `alert_rules`. A rule = (user, filter DSL, channels[], throttle, quiet-hours).
- Filter DSL supports: scanner id, min score, min ML confidence, sector, symbol include/exclude, timeframe, min volume.
- Dispatcher fans out via provider adapters: SES/SendGrid for email, Twilio for SMS/WhatsApp, Telegram Bot API, generic webhook, Web-Push for browser notifications.
- Throttled and deduplicated per (user, symbol, scanner) with a rolling window.

## 14. Auth & RBAC

- JWT access + refresh tokens.
- Roles: `admin`, `user`, `viewer`.
- Optional 2FA (TOTP).
- Rate limits per token (Redis token bucket).
- Password hashing: Argon2id.
- Session revocation via a `refresh_tokens` table.

## 15. Caching Strategy

- **L1 in-process** (LRU) for hot indicator bundles inside a worker's run.
- **L2 Redis** for API read endpoints (per-user cache keys). TTLs:
  - `/scan/latest` — 60s
  - `/symbols/{id}/chart` daily — 5m
  - `/symbols/{id}/chart` intraday — 15s
  - user-scoped watchlist/portfolio — write-through invalidation, no TTL
- **L3 Postgres materialized views** for dashboard aggregates (top breakouts, top reversals) refreshed on `scan_run.succeeded`.

## 16. Observability

- **Structured logs** (JSON) with `run_id`, `symbol`, `scanner_id`, `git_sha`.
- **Metrics** (Prometheus format) exposed at `/metrics` on each service.
- **Traces** optional via OpenTelemetry — enabled by env flag.
- **Run dashboard** — an internal admin page shows scan run stats, per-scanner timings, per-provider quota use, worker queue depth.

## 17. Configuration

Twelve-factor. All config via environment variables surfaced through Pydantic `Settings` classes:

- `DATABASE_URL`, `REDIS_URL`
- `PROVIDER_YAHOO_ENABLED`, `PROVIDER_POLYGON_API_KEY`, etc.
- `SCAN_UNIVERSE_EXCHANGE` (comma-sep)
- `SCAN_TIMEZONE`
- `ALERT_EMAIL_FROM`, `TWILIO_*`, `TELEGRAM_BOT_TOKEN`
- `LLM_PROVIDER`, `ANTHROPIC_API_KEY`
- Feature flags: `ENABLE_INTRADAY`, `ENABLE_ML_RANK`, `ENABLE_LLM_NARRATIVES`

## 18. Deployment Topology

- **Dev**: `docker compose up` brings up api / worker / redis / postgres / frontend with hot reload.
- **Staging**: same compose file, different env, real providers, throttled scan universe.
- **Prod**: compose or Kubernetes; horizontally scaled `api`, `worker-scan`, `worker-alerts`; singleton `scheduler` with leader election via Redis lock; Postgres primary + read replica; Redis with AOF persistence.
- **CI/CD**: GitHub Actions builds images, runs the test matrix, pushes tagged images to registry, deploys via SSH+compose or `kubectl set image`.

## 19. Security Posture

- No secrets in code. `.env` files for dev; secret manager (AWS SM / Doppler / SOPS) for prod.
- All external calls over TLS with pinned CA bundle.
- SQL exclusively via SQLAlchemy parameters; zero string interpolation.
- FastAPI Pydantic models on every request/response.
- CSP + SameSite=Lax cookies on the frontend.
- Dependency scanning in CI (`pip-audit`, `npm audit`).
- Audit log table for admin actions and API key issuance.

## 20. Failure & Recovery

- Every ingest run is idempotent (upsert on `(symbol_id, ts)`).
- Every scan run is idempotent per `(run_id, symbol_id, scanner_id)`.
- Celery task retries with exponential backoff, capped at 5 attempts, dead-letter queue after that.
- Provider rate-limit hits pause the shard and enqueue the remainder to a slower shard automatically.
- Postgres backups: daily base + WAL streaming to object storage; 30-day PITR.
