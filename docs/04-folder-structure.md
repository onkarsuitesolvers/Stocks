# 04 — Folder Structure

Monorepo with a clear split between backend (`backend/`), frontend (`frontend/`), infrastructure (`infra/`), and shared docs (`docs/`). Nothing else lives at the repo root beyond configuration files.

```
Stocks/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── .editorconfig
├── .gitignore
├── .pre-commit-config.yaml
├── .env.example                          # single source of truth for expected env vars
├── docker-compose.yml                    # dev
├── docker-compose.prod.yml               # prod (with real secrets injection)
├── Makefile                              # one-word verbs: `make up`, `make test`, `make lint`, `make fmt`
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── build-and-push.yml
│   │   └── deploy.yml
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
│
├── docs/
│   ├── 01-system-architecture.md
│   ├── 02-database-schema.md
│   ├── 03-api-design.md
│   ├── 04-folder-structure.md            # this file
│   ├── 05-pattern-detection-algorithms.md
│   ├── 06-ui-wireframes.md
│   ├── 07-development-roadmap.md
│   ├── runbooks/
│   │   ├── incident-scan-stuck.md
│   │   ├── incident-provider-down.md
│   │   └── restore-from-backup.md
│   └── adr/                              # architectural decision records
│       ├── 0001-choose-timescaledb.md
│       ├── 0002-celery-vs-arq.md
│       └── ...
│
├── backend/
│   ├── pyproject.toml
│   ├── poetry.lock                       # (or uv.lock; pinned in CI)
│   ├── README.md
│   ├── Dockerfile                        # multi-stage; wheels via uv
│   ├── src/
│   │   └── swingscan/                    # importable package name
│   │       ├── __init__.py
│   │       ├── main.py                   # FastAPI entrypoint
│   │       ├── config.py                 # Pydantic Settings
│   │       ├── logging.py                # structlog config
│   │       ├── di.py                     # dependency injection container
│   │       ├── errors.py                 # canonical error taxonomy
│   │       ├── constants.py
│   │       │
│   │       ├── api/                      # HTTP layer only — no business logic
│   │       │   ├── __init__.py
│   │       │   ├── deps.py               # FastAPI dependencies (current_user, db session, …)
│   │       │   ├── middleware/
│   │       │   │   ├── auth.py
│   │       │   │   ├── rate_limit.py
│   │       │   │   ├── request_id.py
│   │       │   │   └── error_handler.py
│   │       │   ├── v1/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── routes/
│   │       │   │   │   ├── auth.py
│   │       │   │   │   ├── symbols.py
│   │       │   │   │   ├── scan.py
│   │       │   │   │   ├── dashboard.py
│   │       │   │   │   ├── watchlists.py
│   │       │   │   │   ├── portfolios.py
│   │       │   │   │   ├── alerts.py
│   │       │   │   │   ├── backtests.py
│   │       │   │   │   ├── ml.py
│   │       │   │   │   ├── notes.py
│   │       │   │   │   ├── journal.py
│   │       │   │   │   └── admin.py
│   │       │   │   ├── schemas/          # Pydantic request/response models
│   │       │   │   └── openapi.py        # extra doc customization
│   │       │   └── ws/
│   │       │       ├── __init__.py
│   │       │       ├── manager.py        # connection registry, per-channel pub/sub
│   │       │       ├── signals.py
│   │       │       └── prices.py
│   │       │
│   │       ├── domain/                   # pure business models (dataclasses / Pydantic)
│   │       │   ├── __init__.py
│   │       │   ├── symbols.py
│   │       │   ├── ohlcv.py
│   │       │   ├── signals.py
│   │       │   ├── levels.py
│   │       │   ├── patterns.py
│   │       │   ├── scoring.py
│   │       │   ├── risk.py
│   │       │   └── users.py
│   │       │
│   │       ├── db/                       # persistence
│   │       │   ├── __init__.py
│   │       │   ├── engine.py             # SQLAlchemy async engine
│   │       │   ├── session.py
│   │       │   ├── base.py               # declarative base
│   │       │   ├── models/               # SQLAlchemy ORM models — mirror schema in 02
│   │       │   │   ├── exchange.py
│   │       │   │   ├── symbol.py
│   │       │   │   ├── ohlcv.py
│   │       │   │   ├── signal.py
│   │       │   │   ├── scan_run.py
│   │       │   │   ├── level.py
│   │       │   │   ├── trendline.py
│   │       │   │   ├── user.py
│   │       │   │   ├── watchlist.py
│   │       │   │   ├── portfolio.py
│   │       │   │   ├── alert.py
│   │       │   │   ├── backtest.py
│   │       │   │   ├── ml.py
│   │       │   │   └── audit.py
│   │       │   ├── repositories/         # one repo per aggregate; all queries live here
│   │       │   │   ├── symbols.py
│   │       │   │   ├── ohlcv.py
│   │       │   │   ├── signals.py
│   │       │   │   ├── levels.py
│   │       │   │   ├── users.py
│   │       │   │   ├── watchlists.py
│   │       │   │   ├── portfolios.py
│   │       │   │   ├── alerts.py
│   │       │   │   └── backtests.py
│   │       │   └── migrations/           # Alembic
│   │       │       ├── env.py
│   │       │       ├── script.py.mako
│   │       │       └── versions/
│   │       │
│   │       ├── providers/                # market data adapters
│   │       │   ├── __init__.py
│   │       │   ├── base.py               # OHLCVProvider ABC
│   │       │   ├── registry.py
│   │       │   ├── yahoo.py
│   │       │   ├── alpha_vantage.py
│   │       │   ├── polygon.py
│   │       │   ├── twelve_data.py
│   │       │   ├── finnhub.py
│   │       │   ├── nse.py
│   │       │   ├── bse.py
│   │       │   └── quota.py              # rate-limit / backoff / kill-switch
│   │       │
│   │       ├── ingestion/                # provider → normalized OHLCV rows
│   │       │   ├── __init__.py
│   │       │   ├── daily.py
│   │       │   ├── intraday.py
│   │       │   ├── corporate_actions.py
│   │       │   ├── normalize.py          # split/dividend adjust, timezone convert
│   │       │   └── validators.py         # gap detection, sanity checks
│   │       │
│   │       ├── indicators/               # pure functions, vectorized
│   │       │   ├── __init__.py
│   │       │   ├── moving_averages.py
│   │       │   ├── rsi.py
│   │       │   ├── macd.py
│   │       │   ├── stochastic.py
│   │       │   ├── adx.py
│   │       │   ├── bollinger.py
│   │       │   ├── atr.py
│   │       │   ├── supertrend.py
│   │       │   ├── vwap.py
│   │       │   ├── obv.py
│   │       │   ├── cmf.py
│   │       │   ├── mfi.py
│   │       │   ├── pivots.py
│   │       │   ├── fibonacci.py
│   │       │   ├── volume_profile.py
│   │       │   ├── ichimoku.py
│   │       │   └── bundle.py             # IndicatorBundle assembler used by scan workers
│   │       │
│   │       ├── ta/                       # technical-analysis primitives shared by scanners
│   │       │   ├── __init__.py
│   │       │   ├── pivots.py             # swing high/low extraction
│   │       │   ├── trendlines.py         # RANSAC / least-squares fitting
│   │       │   ├── channels.py
│   │       │   ├── levels.py             # S/R clustering (KDE / density)
│   │       │   ├── zones.py              # supply/demand zone extraction
│   │       │   ├── waves.py              # optional Elliott
│   │       │   └── regression.py
│   │       │
│   │       ├── scanners/                 # one file per scanner, auto-registered
│   │       │   ├── __init__.py
│   │       │   ├── base.py               # Scanner protocol + BaseScanner
│   │       │   ├── registry.py           # @register_scanner + discovery
│   │       │   ├── trend/
│   │       │   │   ├── hh_hl.py
│   │       │   │   ├── lh_ll.py
│   │       │   │   ├── sideways.py
│   │       │   │   ├── ema_alignment.py
│   │       │   │   ├── adx_strength.py
│   │       │   │   ├── supertrend_flip.py
│   │       │   │   ├── regression_slope.py
│   │       │   │   └── trend_change.py
│   │       │   ├── reversal/
│   │       │   │   ├── choch.py
│   │       │   │   ├── bos.py
│   │       │   │   ├── first_higher_low.py
│   │       │   │   ├── first_higher_high.py
│   │       │   │   ├── momentum_shift.py
│   │       │   │   ├── v_shape.py
│   │       │   │   └── u_shape.py
│   │       │   ├── pattern/
│   │       │   │   ├── double_bottom.py
│   │       │   │   ├── double_top.py
│   │       │   │   ├── triple_bottom.py
│   │       │   │   ├── triple_top.py
│   │       │   │   ├── head_shoulders.py
│   │       │   │   ├── inv_head_shoulders.py
│   │       │   │   ├── cup_handle.py
│   │       │   │   ├── ascending_triangle.py
│   │       │   │   ├── descending_triangle.py
│   │       │   │   ├── symmetric_triangle.py
│   │       │   │   ├── bull_flag.py
│   │       │   │   ├── bear_flag.py
│   │       │   │   ├── rectangle.py
│   │       │   │   ├── channel_breakout.py
│   │       │   │   ├── rising_wedge.py
│   │       │   │   ├── falling_wedge.py
│   │       │   │   ├── pennant.py
│   │       │   │   ├── rounding_bottom.py
│   │       │   │   ├── rounding_top.py
│   │       │   │   ├── darvas_box.py
│   │       │   │   ├── gap_up_breakout.py
│   │       │   │   ├── gap_down_reversal.py
│   │       │   │   ├── inside_candle_breakout.py
│   │       │   │   ├── nr7.py
│   │       │   │   ├── vcp.py
│   │       │   │   ├── bollinger_squeeze.py
│   │       │   │   └── ma_compression.py
│   │       │   ├── candlestick/
│   │       │   │   ├── hammer.py
│   │       │   │   ├── shooting_star.py
│   │       │   │   ├── doji.py
│   │       │   │   ├── morning_star.py
│   │       │   │   ├── evening_star.py
│   │       │   │   ├── engulfing.py
│   │       │   │   ├── piercing.py
│   │       │   │   ├── dark_cloud.py
│   │       │   │   ├── harami.py
│   │       │   │   ├── marubozu.py
│   │       │   │   ├── spinning_top.py
│   │       │   │   ├── three_white_soldiers.py
│   │       │   │   └── three_black_crows.py
│   │       │   ├── momentum/
│   │       │   │   ├── rsi_oversold.py
│   │       │   │   ├── rsi_overbought.py
│   │       │   │   ├── rsi_divergence.py
│   │       │   │   ├── rsi_failure_swing.py
│   │       │   │   ├── rsi_centerline.py
│   │       │   │   ├── macd_cross.py
│   │       │   │   ├── macd_histogram.py
│   │       │   │   ├── macd_divergence.py
│   │       │   │   ├── macd_zero_cross.py
│   │       │   │   ├── stochastic_bull.py
│   │       │   │   ├── stochastic_bear.py
│   │       │   │   ├── adx_strong.py
│   │       │   │   ├── adx_weak.py
│   │       │   │   └── adx_exhaustion.py
│   │       │   ├── volume/
│   │       │   │   ├── volume_spike.py
│   │       │   │   ├── volume_dry_up.py
│   │       │   │   ├── delivery_volume.py
│   │       │   │   ├── volume_breakout.py
│   │       │   │   ├── obv_trend.py
│   │       │   │   ├── vwap_reclaim.py
│   │       │   │   ├── cmf_bullish.py
│   │       │   │   └── mfi_signal.py
│   │       │   └── crossovers/
│   │       │       ├── ema_5_9.py
│   │       │       ├── ema_9_20.py
│   │       │       ├── ema_20_50.py
│   │       │       ├── ema_50_100.py
│   │       │       ├── ema_100_200.py
│   │       │       ├── golden_cross.py
│   │       │       └── death_cross.py
│   │       │
│   │       ├── engine/                   # orchestration + scoring
│   │       │   ├── __init__.py
│   │       │   ├── context.py            # ScanContext
│   │       │   ├── runner.py             # per-symbol scan runner
│   │       │   ├── batcher.py            # symbol-shard fan-in
│   │       │   ├── scoring.py            # per-signal composite
│   │       │   ├── confluence.py         # cross-scanner boosting
│   │       │   ├── mtf.py                # multi-timeframe aggregator
│   │       │   ├── levels_writer.py      # persistence of S/R & trendlines
│   │       │   └── recommender/
│   │       │       ├── __init__.py
│   │       │       ├── templates/        # Jinja templates per pattern
│   │       │       ├── composer.py       # Tier-1 deterministic
│   │       │       └── llm.py            # Tier-2 Claude wrapper (validated)
│   │       │
│   │       ├── risk/
│   │       │   ├── __init__.py
│   │       │   ├── position_sizing.py
│   │       │   ├── stops.py              # ATR / structure / chandelier
│   │       │   ├── trailing.py
│   │       │   └── rr.py
│   │       │
│   │       ├── ml/
│   │       │   ├── __init__.py
│   │       │   ├── features.py           # feature builders
│   │       │   ├── labeler.py            # forward-return labels
│   │       │   ├── training.py           # walk-forward training loop
│   │       │   ├── inference.py
│   │       │   ├── explain.py            # SHAP-lite contributions
│   │       │   └── registry.py           # model versioning
│   │       │
│   │       ├── backtest/
│   │       │   ├── __init__.py
│   │       │   ├── engine.py             # event-driven core
│   │       │   ├── vectorized.py         # fast path
│   │       │   ├── costs.py              # commission + slippage models
│   │       │   ├── metrics.py            # win rate, PF, Sharpe, Sortino, MDD, …
│   │       │   ├── walk_forward.py
│   │       │   └── reports.py            # HTML/PDF report
│   │       │
│   │       ├── alerts/
│   │       │   ├── __init__.py
│   │       │   ├── dispatcher.py         # rule → channels fan-out
│   │       │   ├── filters.py            # DSL evaluator
│   │       │   ├── throttle.py
│   │       │   └── channels/
│   │       │       ├── email.py
│   │       │       ├── sms.py
│   │       │       ├── whatsapp.py
│   │       │       ├── telegram.py
│   │       │       ├── webpush.py
│   │       │       └── webhook.py
│   │       │
│   │       ├── auth/
│   │       │   ├── __init__.py
│   │       │   ├── jwt.py
│   │       │   ├── passwords.py          # argon2id
│   │       │   ├── totp.py
│   │       │   └── permissions.py
│   │       │
│   │       ├── scheduler/
│   │       │   ├── __init__.py
│   │       │   ├── main.py               # APScheduler entrypoint
│   │       │   ├── leader.py             # Redis-based leader election
│   │       │   └── jobs.py               # cron declarations
│   │       │
│   │       ├── workers/
│   │       │   ├── __init__.py
│   │       │   ├── celery_app.py
│   │       │   ├── ingest_tasks.py
│   │       │   ├── scan_tasks.py
│   │       │   ├── backtest_tasks.py
│   │       │   ├── ml_tasks.py
│   │       │   └── alert_tasks.py
│   │       │
│   │       ├── cache/
│   │       │   ├── __init__.py
│   │       │   ├── keys.py               # key builder helpers
│   │       │   └── client.py             # redis wrapper
│   │       │
│   │       ├── events/                   # redis pubsub topics + payload schemas
│   │       │   ├── __init__.py
│   │       │   ├── topics.py
│   │       │   └── schemas.py
│   │       │
│   │       ├── utils/
│   │       │   ├── time.py               # market clocks, holiday calendars
│   │       │   ├── calendars.py
│   │       │   ├── math.py
│   │       │   ├── json.py               # orjson wrapper
│   │       │   └── determinism.py        # git_sha, params_hash
│   │       │
│   │       └── cli/                      # `python -m swingscan …` operational commands
│   │           ├── __init__.py
│   │           ├── main.py               # Typer app
│   │           ├── ingest.py             # `swingscan ingest daily --exchange NSE`
│   │           ├── scan.py               # `swingscan scan --preset id`
│   │           ├── backtest.py
│   │           ├── ml.py
│   │           ├── migrate.py            # alembic wrapper
│   │           └── seed.py               # symbol universe seeding
│   │
│   └── tests/
│       ├── conftest.py
│       ├── unit/
│       │   ├── indicators/
│       │   ├── ta/
│       │   ├── scanners/                 # per-pattern golden-data tests
│       │   ├── engine/
│       │   ├── risk/
│       │   ├── backtest/
│       │   ├── ml/
│       │   ├── alerts/
│       │   └── auth/
│       ├── integration/
│       │   ├── api/                      # HTTPX + testcontainers (postgres, redis)
│       │   ├── ingestion/                # provider adapter integration (recorded cassettes)
│       │   ├── db/                       # repositories + migrations up/down
│       │   └── ws/
│       ├── e2e/
│       │   └── daily_cycle_test.py       # full ingest→scan→alert flow
│       ├── perf/
│       │   └── scan_throughput.py        # pytest-benchmark
│       └── fixtures/
│           ├── ohlcv/                    # golden CSVs per pattern
│           │   ├── double_bottom_perfect.csv
│           │   ├── double_bottom_rounded.csv
│           │   ├── head_shoulders.csv
│           │   └── …
│           └── responses/                # recorded provider payloads
│
├── frontend/
│   ├── package.json
│   ├── pnpm-lock.yaml
│   ├── next.config.js
│   ├── tailwind.config.ts
│   ├── postcss.config.js
│   ├── tsconfig.json
│   ├── Dockerfile
│   ├── .env.example
│   ├── public/
│   │   ├── favicon.svg
│   │   └── og.png
│   ├── src/
│   │   ├── app/                          # Next.js app router
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx                  # dashboard
│   │   │   ├── (auth)/
│   │   │   │   ├── login/page.tsx
│   │   │   │   └── register/page.tsx
│   │   │   ├── scanner/
│   │   │   │   ├── page.tsx
│   │   │   │   └── [preset]/page.tsx
│   │   │   ├── symbols/[id]/page.tsx
│   │   │   ├── watchlist/page.tsx
│   │   │   ├── portfolio/page.tsx
│   │   │   ├── backtests/
│   │   │   │   ├── page.tsx
│   │   │   │   └── [id]/page.tsx
│   │   │   ├── alerts/page.tsx
│   │   │   ├── journal/page.tsx
│   │   │   ├── settings/page.tsx
│   │   │   └── admin/…
│   │   ├── components/
│   │   │   ├── charts/
│   │   │   │   ├── CandlestickChart.tsx      # TradingView Lightweight Charts wrapper
│   │   │   │   ├── EquityCurveChart.tsx      # Plotly
│   │   │   │   ├── DrawdownChart.tsx
│   │   │   │   ├── HeatmapChart.tsx
│   │   │   │   ├── overlays/
│   │   │   │   │   ├── PatternOverlay.tsx
│   │   │   │   │   ├── TrendlineOverlay.tsx
│   │   │   │   │   ├── LevelsOverlay.tsx
│   │   │   │   │   └── AnnotationsOverlay.tsx
│   │   │   │   └── indicators/
│   │   │   │       ├── RsiPane.tsx
│   │   │   │       ├── MacdPane.tsx
│   │   │   │       └── VolumePane.tsx
│   │   │   ├── scanner/
│   │   │   │   ├── ResultsTable.tsx
│   │   │   │   ├── FiltersPanel.tsx
│   │   │   │   ├── ScoreBadge.tsx
│   │   │   │   └── SignalDrawer.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── MarketOverviewCard.tsx
│   │   │   │   ├── BreadthCard.tsx
│   │   │   │   ├── TopMoversCard.tsx
│   │   │   │   └── SignalListCard.tsx
│   │   │   ├── ui/                       # shadcn-style primitives
│   │   │   │   ├── button.tsx
│   │   │   │   ├── card.tsx
│   │   │   │   ├── dialog.tsx
│   │   │   │   ├── input.tsx
│   │   │   │   ├── table.tsx
│   │   │   │   ├── select.tsx
│   │   │   │   ├── badge.tsx
│   │   │   │   ├── tabs.tsx
│   │   │   │   └── toast.tsx
│   │   │   └── layout/
│   │   │       ├── AppShell.tsx
│   │   │       ├── Sidebar.tsx
│   │   │       ├── TopBar.tsx
│   │   │       └── ThemeToggle.tsx
│   │   ├── lib/
│   │   │   ├── api.ts                    # typed client for the OpenAPI schema
│   │   │   ├── ws.ts                     # WebSocket client with reconnection
│   │   │   ├── auth.ts
│   │   │   ├── format.ts
│   │   │   └── query.ts                  # tanstack-query keys + fetchers
│   │   ├── hooks/
│   │   │   ├── useSignals.ts
│   │   │   ├── useSymbol.ts
│   │   │   ├── useChart.ts
│   │   │   └── useLiveScanRun.ts
│   │   ├── styles/
│   │   │   └── globals.css
│   │   └── types/
│   │       └── api.ts                    # generated from OpenAPI
│   ├── tests/
│   │   ├── unit/
│   │   │   └── components/
│   │   └── e2e/                          # Playwright
│   │       ├── dashboard.spec.ts
│   │       ├── scanner.spec.ts
│   │       ├── symbol_page.spec.ts
│   │       └── backtest.spec.ts
│   └── scripts/
│       └── generate-types.ts             # openapi → src/types/api.ts
│
├── infra/
│   ├── nginx/
│   │   ├── nginx.conf
│   │   └── snippets/
│   ├── postgres/
│   │   └── init.sql                      # timescale + citext extensions
│   ├── redis/
│   │   └── redis.conf
│   ├── grafana/
│   │   └── dashboards/
│   ├── prometheus/
│   │   └── prometheus.yml
│   ├── k8s/                              # optional
│   │   ├── api.yaml
│   │   ├── worker.yaml
│   │   ├── scheduler.yaml
│   │   └── ingress.yaml
│   └── scripts/
│       ├── bootstrap.sh
│       └── restore.sh
│
└── scripts/                              # repo-wide helpers
    ├── dev.sh                            # boot dev stack + tail logs
    ├── seed_universe.py                  # populate exchanges + symbols
    ├── benchmark_scan.py
    └── openapi_export.py
```

Design rules baked into this layout:

1. **HTTP layer holds no business logic.** `api/` translates requests to service calls; every calculation lives in `engine/`, `indicators/`, `ta/`, `scanners/`, `risk/`, `ml/`, or `backtest/`.
2. **Repositories are the only place SQL is written.** Everything else goes through them.
3. **Scanners are drop-in files.** No engine change is required to add one.
4. **Providers are drop-in files** behind `providers/base.py:OHLCVProvider`.
5. **Tests mirror the source tree** so navigating from a module to its tests is trivial.
6. **Frontend and backend never share process state** — only HTTP/WS.
