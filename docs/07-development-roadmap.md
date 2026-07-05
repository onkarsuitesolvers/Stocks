# 07 — Development Roadmap

Phased delivery. Each phase produces a shippable increment behind feature flags, with tests, docs, and a demo-able capability. Phases are sequenced so the platform is usable as early as possible — a scanner that works on 100 NSE symbols with 3 patterns and no ML is a real product; everything else is depth.

Every phase includes:
- **Deliverables** — the concrete work.
- **Exit criteria** — measurable statements that must be true before the phase is signed off.
- **Tests** — the test surface added.
- **Runbook additions** — any operational procedures introduced.

Sequencing:

```
Phase 0 (Foundation)
  ├─ Phase 1 (Data Ingestion)
  │    ├─ Phase 2 (Indicator + TA Core)
  │    │    ├─ Phase 3 (First Scanners + Engine)
  │    │    │    ├─ Phase 4 (API + Frontend Shell + Symbol Page)
  │    │    │    │    ├─ Phase 5 (Scanner UI + Dashboard)
  │    │    │    │    │    ├─ Phase 6 (Full Scanner Fleet)
  │    │    │    │    │    │    ├─ Phase 7 (Backtesting)
  │    │    │    │    │    │    │    ├─ Phase 8 (ML Ranking)
  │    │    │    │    │    │    │    │    ├─ Phase 9 (Alerts + Users + Portfolio)
  │    │    │    │    │    │    │    │    │    ├─ Phase 10 (Multi-timeframe + Intraday)
  │    │    │    │    │    │    │    │    │    │    ├─ Phase 11 (Hardening + Deploy)
  │    │    │    │    │    │    │    │    │    │    │    └─ Phase 12 (Beyond MVP)
```

---

## Phase 0 — Foundation (repo, tooling, CI)

**Deliverables**
- Repo bootstrap: monorepo layout from `04-folder-structure.md`.
- Backend: `pyproject.toml`, `uv` or Poetry, lockfile, `pre-commit` (ruff, black, mypy strict for `swingscan.*`).
- Frontend: `pnpm`, Next.js app, Tailwind, TypeScript strict, ESLint + Prettier.
- Docker: `docker-compose.yml` with `api`, `worker`, `redis`, `postgres` (TimescaleDB image), `frontend`, `nginx`. Hot reload for both services.
- `.env.example` covering every setting in `swingscan/config.py`.
- GitHub Actions:
  - `ci.yml`: lint, typecheck, unit tests, `alembic upgrade head && downgrade -1 && upgrade head`, frontend build + typecheck.
  - `build-and-push.yml`: on tag, build images and push to registry.
- `Makefile` with `up`, `down`, `logs`, `fmt`, `lint`, `test`, `migrate`, `seed`.
- Structured logging + request ID middleware.
- Health endpoints `/healthz`, `/readyz`, `/metrics`.
- `docs/adr/` for architectural decisions.

**Exit criteria**
- `make up` yields a working dev stack in under 60 seconds on a fresh clone.
- CI runs green on a trivial change.
- `swingscan --help` prints the CLI skeleton.
- `pytest` runs the empty test suite in under 5 seconds.

**Tests**
- Config parsing, error taxonomy, request-id middleware, health endpoints.

---

## Phase 1 — Data Ingestion

**Deliverables**
- `providers/base.py` OHLCVProvider protocol with async methods for `daily`, `intraday`, `corporate_actions`.
- Adapters: **Yahoo Finance** first (public), then **Polygon**, **Twelve Data**, **Alpha Vantage**, **Finnhub**, then **NSE** and **BSE** direct.
- `providers/quota.py`: token-bucket rate limiting per provider, exponential backoff, circuit breaker.
- `ingestion/normalize.py`: split/dividend adjustment, timezone alignment, cross-provider consistency checks.
- `ingestion/validators.py`: monotonicity, gap detection, sanity thresholds (impossible OHLC).
- Alembic migrations for `exchanges`, `sectors`, `industries`, `symbols`, `symbol_aliases`, `ohlcv_daily`, `ohlcv_intraday`, `corporate_actions`, `ingest_runs`, `ingest_run_items`, `providers`, `provider_usage`.
- CLI: `swingscan seed universe --exchange NSE` populates symbol master; `swingscan ingest daily --exchange NSE` refreshes OHLCV.
- Celery task `ingest.refresh_daily` idempotent, batched, retryable.

**Exit criteria**
- Seed the NSE universe (1500+ symbols) end-to-end.
- Daily ingest for 1500 symbols completes in under 15 minutes against Yahoo with default quota.
- Zero duplicate rows for the same `(symbol_id, ts)`.
- Corporate actions correctly adjust historical closes; a spot check against 5 known splits/dividends passes.

**Tests**
- Unit: normalize (split/div), validators, quota manager, backoff.
- Integration: recorded provider payloads → normalized → DB (per adapter).
- Property tests: idempotency (running twice yields no diff).

**Runbook**
- `docs/runbooks/incident-provider-down.md`.

---

## Phase 2 — Indicator + TA Core

**Deliverables**
- All modules in `indicators/`: MAs, RSI, MACD, Stochastic, ADX, Bollinger, ATR, Supertrend, VWAP, OBV, CMF, MFI, Pivots, Fibonacci, Volume Profile, Ichimoku.
- All modules in `ta/`: pivots, trendlines (RANSAC), channels, level clustering (KDE), zigzag, zones, waves (optional), regression.
- `indicators/bundle.py`: `IndicatorBundle` computed once per symbol per timeframe.
- Golden fixture set in `tests/fixtures/ohlcv/` — synthetic and real-world OHLCV.
- Cross-check every indicator against TA-Lib on the same series for regression protection.

**Exit criteria**
- Every indicator matches TA-Lib within 1e-6 on the golden series (adjust for adaptation choices, documented per indicator).
- `IndicatorBundle` for one symbol builds in under 20ms on a 500-bar frame.
- Zigzag + swing extraction validated visually and by unit tests.

**Tests**
- Unit per indicator (values, edge cases: NaN handling, short series).
- Unit per TA primitive (swing points, trendline fitting, level clustering).
- Property tests: monotonicity of RSI given monotone input, MACD symmetry, etc.

---

## Phase 3 — First Scanners + Engine

**Deliverables**
- `scanners/base.py` `Scanner` protocol; `scanners/registry.py` decorator-based registration; auto-discovery.
- `engine/context.py` `ScanContext`; `engine/runner.py` per-symbol runner; `engine/batcher.py` fan-in.
- `engine/scoring.py` composite score; `engine/confluence.py` cross-scanner boosts.
- `engine/recommender/composer.py` Tier-1 narratives.
- First scanners (representative across categories):
  - Trend: `hh_hl`, `lh_ll`, `ema_alignment`, `supertrend_flip`.
  - Reversal: `first_higher_low`, `bos`, `choch`.
  - Pattern: `double_bottom`, `cup_handle`, `ascending_triangle`, `bull_flag`.
  - Candlestick: `hammer`, `bullish_engulfing`, `morning_star`.
  - Momentum: `rsi_oversold`, `macd_cross`.
  - Volume: `volume_spike`, `vwap_reclaim`.
  - Crossovers: `ema_20_50`, `golden_cross`.
- `scan.daily` Celery task orchestrating the daily cycle.
- Alembic migrations for `scanners_catalog`, `patterns_catalog`, `signals`, `signal_scores`, `signal_levels`, `signal_patterns`, `signal_indicator_snapshot`, `scan_runs`, `scan_run_items`, `support_resistance`, `trendlines`.

**Exit criteria**
- End-to-end daily scan on 1500 NSE symbols completes in under 5 minutes on a 4-worker box.
- For a hand-labeled golden set of 20 known double-bottom cases, precision ≥ 0.90.
- Every scanner has at least one positive and one negative golden test.

**Tests**
- Unit per scanner with golden CSVs and near-miss negatives.
- Integration: run the daily cycle end-to-end on a fixture universe; assert signal count within expected ranges.

---

## Phase 4 — API + Frontend Shell + Symbol Page

**Deliverables**
- FastAPI app with the middleware stack, auth stubs, error handler, OpenAPI spec at `/openapi.json`.
- Auth: registration, login, refresh, `me` (Phase 9 hardens 2FA/API keys).
- Endpoints: `/symbols`, `/symbols/{id}`, `/symbols/{id}/chart`, `/scan/scanners`, `/scan/runs/latest`, `/scan/results`, `/scan/results/{id}`.
- Frontend app shell: layout, sidebar, top bar, theme toggle.
- Symbol page: TradingView Lightweight Charts wrapper, timeframe switcher, EMA/BB/VWAP overlays, S/R and trendline overlays, RSI + MACD + Volume panes, entry/stop/target pins.
- Typed client generation from OpenAPI (`frontend/scripts/generate-types.ts`).

**Exit criteria**
- Signed-in user can load the symbol page for RELIANCE and see today's OHLCV with overlays, S/R, trendlines, and any signal from Phase 3.
- Symbol page interactive on 1D and 1W within 300ms after data load.
- OpenAPI spec matches Pydantic schemas; typed client compiles.

**Tests**
- Backend integration (HTTPX) for the endpoints.
- Frontend unit tests (component-level) for chart wrapper and overlays with a stub data set.
- Playwright: symbol page renders and switches timeframes.

---

## Phase 5 — Scanner UI + Dashboard

**Deliverables**
- `/scanner` page: filters, virtualized table, signal drawer, bulk actions, ad-hoc modal.
- `/` dashboard: overview cards, breadth, sector heat, top-of-list widgets.
- Materialized views for dashboard aggregates + refresh on `scan_run.succeeded`.
- WebSocket `signals` channel with live-updates + "Show new" pill.

**Exit criteria**
- Dashboard first paint under 1s on a warm cache; scanner table renders 5,000 rows without jank.
- Live signals appear on the scanner and dashboard while a run is in progress.

**Tests**
- Playwright: scanner filter → row click → drawer → add-to-watchlist.
- Playwright: dashboard cards populate; live updates arrive.

---

## Phase 6 — Full Scanner Fleet

**Deliverables**
- Implement every remaining scanner per `05-pattern-detection-algorithms.md`:
  - Patterns: DoubleTop, TripleBottom, TripleTop, H&S, InvH&S, DescTriangle, SymTriangle, BearFlag, Rectangle, ChannelBreakout, RisingWedge, FallingWedge, Pennant, RoundingBottom, RoundingTop, DarvasBox, GapUpBreakout, GapDownReversal, InsideCandleBreakout, NR7, VCP, BollingerSqueeze, MACompression.
  - Candlestick: ShootingStar, Doji, EveningStar, BearishEngulfing, Piercing, DarkCloud, Harami, Marubozu, SpinningTop, ThreeWhiteSoldiers, ThreeBlackCrows.
  - Momentum: RSIOverbought, RSIDivergence, RSIFailureSwing, RSICenterline, MACDBearishCross, MACDHistExpansion, MACDDivergence, MACDZeroCross, StochBull, StochBear, ADXStrong, ADXWeak, ADXExhaustion.
  - Volume: AvgVolChange, VolumeDryUp, DeliveryVolume, VolumeBreakout, OBVTrend, CMFBullish, MFISignal.
  - Trend: Sideways, ADXStrength, RegressionSlope, TrendChange.
  - Reversal: StoppedLowerLows, StoppedLowerHighs, FirstHigherHigh, MomentumShift, VShape, UShape.
  - Crossovers: EMA 5/9, 9/20, 20/50, 50/100, 100/200, DeathCross.
- `engine/mtf.py` runs each scanner across the required timeframes.
- Full pattern overlay set on the symbol page.

**Exit criteria**
- Every scanner has golden tests (positive + negative).
- Full daily scan (all scanners × NSE universe × daily) completes in under 15 minutes on a 4-worker box.

**Tests**
- Unit per scanner (this phase adds ~60 scanner test modules).
- Integration: composite signals with confluence produce the expected boost.

---

## Phase 7 — Backtesting

**Deliverables**
- `backtest/engine.py` event-driven core; `backtest/vectorized.py` fast path.
- Cost model: commission, slippage (bps + ATR-scaled), taxes (jurisdiction), impact.
- Walk-forward runner in `backtest/walk_forward.py`.
- Metrics module: win rate, PF, avg R, expectancy, Sharpe, Sortino, Calmar, MDD, ulcer index, tail ratio, monthly heat.
- Backtest API + queue + `backtests`, `backtest_trades`, `backtest_equity_curve` tables.
- Frontend: `/backtests` list, new backtest form, live progress via WS, report page with Plotly equity/drawdown/heat and trade table.

**Exit criteria**
- Backtest of DoubleBottom on NSE large-caps (2020-2026) runs in under 10 minutes.
- Metrics match a reference implementation (`ffn` / `quantstats`) within 1e-4 on the same trade set.
- Report page renders and exports CSV/PDF.

**Tests**
- Unit: metrics vs. `quantstats` reference.
- Integration: end-to-end backtest on a small universe with deterministic seeds.

---

## Phase 8 — ML Ranking

**Deliverables**
- Feature builder in `ml/features.py`.
- Labeler with forward-return targets (`5d`, `10d`, `20d`).
- LightGBM ranker in `ml/training.py` with walk-forward retraining.
- Inference in `ml/inference.py` writing to `ml_predictions`.
- Model registry with active version, artifact URI, metrics.
- Feature contributions via TreeSHAP for the signal drawer.
- Scheduler job: monthly retrain; per-day inference tacked onto the scan run.

**Exit criteria**
- ML ranker improves precision-at-top-50 by ≥ 15% vs. rule-based composite on a 2-year holdout.
- Predictions are stored with the model version and feature snapshot hash for auditability.

**Tests**
- Unit: feature builders, labeler edge cases (short history, corporate actions).
- Integration: train a tiny model on fixtures, predict, ensure output well-formed.

---

## Phase 9 — Alerts + Users + Portfolio

**Deliverables**
- Alert dispatcher, filter DSL evaluator, throttling, quiet hours.
- Channels: email (SendGrid/SES), SMS/WhatsApp (Twilio), Telegram, Web-Push, generic webhook.
- 2FA (TOTP), API keys, audit log.
- Portfolios, positions, trades, notes, journal.
- Watchlists CRUD.
- Frontend for all of the above.

**Exit criteria**
- Alert rule matches a live signal → user receives on chosen channels within 10s.
- Portfolio equity computed correctly after fills; open/closed transitions consistent with signal outcomes.
- Journal entries persist markdown + tags + mood + links.

**Tests**
- Unit: filter DSL, throttler, portfolio arithmetic.
- Integration: rule → dispatcher → mocked channels; portfolio ledger tests.

---

## Phase 10 — Multi-timeframe + Intraday

**Deliverables**
- Intraday ingestion (1m, 5m, 15m, 1h, 4h) behind `ENABLE_INTRADAY`.
- Timeframe stack passed to every scanner; MTF confluence in scoring.
- Scanner presets scoped to timeframe, and per-timeframe result routing.
- UI: intraday timeframe tabs on the scanner and symbol pages.

**Exit criteria**
- 15-minute intraday scan cycle on 500-symbol watchlist completes in under 3 minutes.
- MTF scoring boosts/penalizes signals as specified in §15 of the algorithms doc.

**Tests**
- Unit: MTF aggregator.
- Integration: intraday fixture with cross-timeframe confirmation.

---

## Phase 11 — Hardening + Deploy

**Deliverables**
- Load test with `locust` on scanner endpoints; tune indexes, caches, and worker concurrency.
- Prometheus + Grafana dashboards: scan latency, per-scanner timings, queue depth, provider quota use, alert delivery success.
- Postgres backups + PITR runbook.
- Rate limiting per user + per API key.
- Secret manager integration (SOPS or Doppler).
- Prod docker-compose or Kubernetes manifests.
- Security review checklist executed (OWASP, dependency audits).
- Documentation: complete OpenAPI + module docstrings + runbooks.

**Exit criteria**
- p99 API latency for `/scan/results` under 400ms with a warm cache.
- Backup restore tested end-to-end.
- Security review: no high-severity findings.

**Tests**
- Load: locust scripts and results committed.
- Chaos: kill a worker mid-scan; scan completes with the remaining workers.

---

## Phase 12 — Beyond MVP

Ordered by value, delivered on demand:

1. **Options greeks + OI heatmap** for NSE derivatives.
2. **Sector rotation model** (Relative Rotation Graph).
3. **Fundamental filters** (P/E, ROE, growth) alongside technical.
4. **News + earnings-day context** wired into the signal drawer.
5. **Community presets** — publish/share presets, upvote quality.
6. **Broker integration** for one-click position entry (via a broker adapter layer).
7. **Mobile app** — React Native reusing the API and typed client.
8. **Auto-tuning** — Bayesian search over scanner parameters per symbol on backtest metrics.
9. **LLM narratives Tier 2** always-on with per-user budget caps.
10. **Public API + SDKs**.

---

## Cross-cutting Practices

- **Every phase ends with docs.** Module-level `README.md` and updated `docs/adr/`.
- **Every PR** must ship tests for new code paths and update `CHANGELOG.md`.
- **Feature flags** gate every new capability from users until the phase is signed off.
- **Migrations** in every schema-changing PR; up/down tested in CI.
- **Determinism** enforced: every signal record retains `git_sha` + `params_hash`.
- **Observability first.** No feature is complete without metrics + logs.

## Rough Sequencing

- **Weeks 1-2:** Phase 0-1.
- **Weeks 3-4:** Phase 2-3.
- **Weeks 5-6:** Phase 4-5.
- **Weeks 7-10:** Phase 6 (scanner fleet + tests).
- **Weeks 11-13:** Phase 7 (backtesting).
- **Weeks 14-15:** Phase 8 (ML).
- **Weeks 16-18:** Phase 9 (alerts, users, portfolio).
- **Weeks 19-20:** Phase 10 (MTF + intraday).
- **Weeks 21-22:** Phase 11 (hardening + deploy).

This is a target rhythm, not a commitment; scanner fidelity and pattern precision take priority over speed.
