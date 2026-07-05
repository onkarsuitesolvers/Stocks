# 02 — Database Schema

Target DBMS: **PostgreSQL 16** with the **TimescaleDB** extension for OHLCV hypertables. SQLite is supported for local dev; TimescaleDB features are optional and gracefully degrade to plain btree indexes.

All tables use `bigserial`/`uuid` PKs, `created_at`/`updated_at` timestamps with `TIMESTAMPTZ`, and soft-delete (`deleted_at NULL`) on user-owned resources. Foreign keys are `ON DELETE RESTRICT` by default; user-child rows cascade.

Naming: `snake_case`, singular for singleton config (`app_settings`), plural for everything else.

---

## 1. Reference & Universe

### `exchanges`
```
id                serial PK
code              text unique   -- 'NSE', 'BSE', 'NYSE', 'NASDAQ'
name              text
country           text
currency          text
timezone          text
open_time         time
close_time        time
holiday_calendar  text          -- calendar id in pandas_market_calendars
is_active         boolean       default true
created_at, updated_at
```

### `sectors`
```
id            serial PK
name          text unique
gics_code     text
```

### `industries`
```
id           serial PK
sector_id    FK sectors
name         text
```

### `symbols`
```
id                 bigserial PK
exchange_id        FK exchanges
ticker             text
name               text
isin               text
sector_id          FK sectors nullable
industry_id        FK industries nullable
market_cap_bucket  text          -- 'large' | 'mid' | 'small' | 'micro'
market_cap_value   numeric(20,2) nullable
avg_daily_volume   bigint        nullable
listing_date       date          nullable
is_active          boolean       default true
metadata           jsonb         default '{}'::jsonb
created_at, updated_at

unique (exchange_id, ticker)
index  (sector_id, industry_id)
index  (is_active) where is_active
```

### `symbol_aliases`
Provider-specific ticker mapping, e.g. `RELIANCE.NS` for Yahoo and `RELIANCE` for NSE direct.
```
id            bigserial PK
symbol_id     FK symbols
provider      text
provider_id   text
unique (provider, provider_id)
```

---

## 2. Price Data (Hypertables)

### `ohlcv_daily`
```
symbol_id     FK symbols
ts            timestamptz         -- market-close UTC
open          numeric(18,6)
high          numeric(18,6)
low           numeric(18,6)
close         numeric(18,6)
volume        bigint
adj_close     numeric(18,6)       -- split/dividend-adjusted
provider      text                 -- attribution
snapshot_id   uuid                 -- ingest run producing this row
primary key (symbol_id, ts)
```
`SELECT create_hypertable('ohlcv_daily', 'ts', chunk_time_interval => interval '1 year');`
Compressed after 6 months.

### `ohlcv_intraday`
Same columns; hypertable on `ts` with 1-week chunks. Separate table per timeframe would explode chunk count — instead one table with:
```
timeframe     text         -- '1m'|'5m'|'15m'|'1h'|'4h'
primary key (symbol_id, timeframe, ts)
```
`SELECT create_hypertable('ohlcv_intraday', 'ts', chunk_time_interval => interval '7 days');`

### `ohlcv_weekly`, `ohlcv_monthly`
Materialized from `ohlcv_daily` via TimescaleDB continuous aggregates. No manual writes.

### `corporate_actions`
```
id           bigserial PK
symbol_id    FK symbols
ex_date      date
action_type  text            -- 'split' | 'dividend' | 'bonus' | 'rights'
ratio        numeric(18,8)   -- for splits/bonuses
amount       numeric(18,6)   -- for dividends
```

---

## 3. Ingestion & Runs

### `ingest_runs`
```
id            bigserial PK
provider      text
timeframe     text
started_at    timestamptz
finished_at   timestamptz nullable
status        text          -- 'running' | 'succeeded' | 'partial' | 'failed'
symbols_ok    int
symbols_err   int
error_summary jsonb
```

### `ingest_run_items`
```
id            bigserial PK
run_id        FK ingest_runs
symbol_id     FK symbols
status        text
rows_written  int
error         text
```

### `scan_runs`
```
id             uuid PK
started_at     timestamptz
finished_at    timestamptz nullable
status         text                 -- 'running' | 'succeeded' | 'partial' | 'failed'
exchange_id    FK exchanges
timeframe      text
universe_size  int
signals_count  int
git_sha        text
params_hash    text
```

### `scan_run_items`
```
id            bigserial PK
run_id        FK scan_runs
symbol_id     FK symbols
scanner_id    text
duration_ms   int
signals_found int
error         text
index (run_id, scanner_id)
```

---

## 4. Signals & Patterns

### `scanners_catalog`
Populated on service start from the scanner registry (not user-editable).
```
id                text PK          -- 'double_bottom_v2'
name              text
category          text             -- 'trend' | 'reversal' | 'pattern' | 'candlestick' | 'momentum' | 'volume'
description       text
default_weights   jsonb
version           text
is_active         boolean
```

### `patterns_catalog`
```
id            text PK              -- 'double_bottom' | 'head_shoulders' | ...
label         text
family        text                 -- 'reversal' | 'continuation' | 'candlestick' | 'consolidation'
bullish       boolean
description   text
```

### `signals`
```
id                    uuid PK
scan_run_id           FK scan_runs
symbol_id             FK symbols
scanner_id            FK scanners_catalog
timeframe             text
bias                  text                 -- 'long' | 'short'
detected_at           timestamptz          -- last bar time
confidence            numeric(5,4)         -- rule-based 0..1
ml_confidence         numeric(5,4)         nullable
composite_score       int                  -- 0..100
ml_rank               int                  nullable
expected_holding_days int                  nullable
narrative_short       text
narrative_long        text                 -- Tier-1 or Tier-2
provenance            jsonb                -- {git_sha, params_hash, ...}
created_at
index (symbol_id, detected_at desc)
index (scan_run_id)
index (composite_score desc, detected_at desc)
```

### `signal_scores`
Per-dimension scores, one row per signal.
```
signal_id       FK signals PK
trend           smallint
momentum        smallint
pattern         smallint
volume          smallint
breakout        smallint
risk            smallint
reward          smallint
overall         smallint
```

### `signal_levels`
```
id            bigserial PK
signal_id     FK signals
kind          text                 -- 'entry' | 'stop' | 'target'
seq           smallint             -- entry=0, stop=0, target=1..3
price         numeric(18,6)
rr            numeric(6,3) nullable
rationale     text
```

### `signal_patterns`
A signal may cite multiple patterns (confluence).
```
id                  bigserial PK
signal_id           FK signals
pattern_id          FK patterns_catalog
strength            numeric(5,4)
pivots              jsonb             -- normalized pattern-specific anchor points
neckline            jsonb nullable    -- {p1: {ts, price}, p2: {ts, price}}
projected_target    numeric(18,6) nullable
metadata            jsonb
```

### `signal_indicator_snapshot`
Frozen indicator values at detection time — no lookups needed later to explain the signal.
```
signal_id       FK signals PK
snapshot        jsonb              -- {rsi14, macd:{...}, ema:{5,9,20,50,100,200}, adx14, atr14, bb:{...}, vwap, obv, cmf20, mfi14, supertrend:{...}}
```

### `signal_history`
Post-detection outcome tracking for backtest and ML labeling.
```
signal_id       FK signals PK
outcome         text          -- 'target1' | 'target2' | 'target3' | 'stopped' | 'expired' | 'open'
outcome_ts      timestamptz nullable
mae             numeric(18,6) -- max adverse excursion
mfe             numeric(18,6) -- max favorable excursion
r_realized      numeric(6,3)
```

---

## 5. Trendlines & Levels

### `support_resistance`
Persistent cross-run S/R map per symbol. Updated on each successful daily scan; old levels expire.
```
id             bigserial PK
symbol_id      FK symbols
timeframe      text
kind           text            -- 'support' | 'resistance' | 'supply_zone' | 'demand_zone' | 'pivot'
top_price      numeric(18,6)
bottom_price   numeric(18,6)   -- equal to top for a line
touches        int
first_seen_ts  timestamptz
last_touch_ts  timestamptz
strength       numeric(5,4)
active         boolean
index (symbol_id, timeframe, active)
```

### `trendlines`
```
id             bigserial PK
symbol_id      FK symbols
timeframe      text
kind           text                -- 'support' | 'resistance' | 'channel_top' | 'channel_bottom'
p1_ts          timestamptz
p1_price       numeric(18,6)
p2_ts          timestamptz
p2_price       numeric(18,6)
slope          numeric(18,10)
touches        int
r_squared      numeric(6,4)
active         boolean
```

---

## 6. Users, Auth, Preferences

### `users`
```
id             uuid PK
email          citext unique
password_hash  text
role           text                -- 'admin' | 'user' | 'viewer'
plan           text                -- 'free' | 'pro' | 'enterprise'
tz             text                default 'UTC'
locale         text                default 'en'
totp_secret    text nullable
is_active      boolean             default true
created_at, updated_at
```

### `refresh_tokens`
```
id             uuid PK
user_id        FK users
token_hash     text
issued_at      timestamptz
expires_at     timestamptz
revoked_at     timestamptz nullable
device        jsonb                 -- ua, ip fingerprint
```

### `user_settings`
```
user_id                  FK users PK
theme                    text        default 'dark'
default_exchange_id      FK exchanges
default_timeframe        text
risk_per_trade_pct       numeric(5,3) default 1.000
account_equity           numeric(18,2) nullable
number_format            text
notification_prefs       jsonb
llm_provider             text nullable
llm_api_key_encrypted    bytea nullable
```

### `api_keys`
Personal access tokens for the public API.
```
id             uuid PK
user_id        FK users
name           text
prefix         text          -- shown in UI
key_hash       text          -- Argon2
scopes         text[]
last_used_at   timestamptz nullable
expires_at     timestamptz nullable
revoked_at     timestamptz nullable
```

### `audit_log`
```
id           bigserial PK
user_id      FK users nullable
action       text
target_kind  text
target_id    text
ip           inet
ua           text
metadata     jsonb
ts           timestamptz default now()
```

---

## 7. Watchlists, Portfolio, Journal

### `watchlists`
```
id           uuid PK
user_id      FK users
name         text
is_default   boolean
created_at, updated_at
```

### `watchlist_items`
```
watchlist_id  FK watchlists
symbol_id     FK symbols
added_at      timestamptz
note          text
primary key (watchlist_id, symbol_id)
```

### `portfolios`
```
id           uuid PK
user_id      FK users
name         text
base_currency text
starting_equity numeric(18,2)
created_at
```

### `positions`
```
id           uuid PK
portfolio_id FK portfolios
symbol_id    FK symbols
status       text                 -- 'open' | 'closed'
side         text                 -- 'long' | 'short'
qty          numeric(18,6)
avg_entry    numeric(18,6)
stop         numeric(18,6) nullable
target       numeric(18,6) nullable
signal_id    FK signals nullable
opened_at    timestamptz
closed_at    timestamptz nullable
```

### `trades`
Individual fills; positions are aggregates.
```
id           uuid PK
position_id  FK positions
side         text                 -- 'buy' | 'sell'
qty          numeric(18,6)
price        numeric(18,6)
fee          numeric(18,6)
ts           timestamptz
```

### `notes`
```
id           uuid PK
user_id      FK users
target_kind  text                 -- 'symbol' | 'signal' | 'trade'
target_id    text
body         text
created_at, updated_at
```

### `trade_journal_entries`
```
id            uuid PK
user_id       FK users
position_id   FK positions nullable
signal_id     FK signals nullable
title         text
body          text                 -- markdown
mood          smallint             -- 1..5
tags          text[]
created_at, updated_at
```

---

## 8. Alerts

### `alert_rules`
```
id          uuid PK
user_id     FK users
name        text
filter      jsonb                  -- DSL
channels    text[]                 -- ['email','telegram','webhook']
throttle_seconds int default 3600
quiet_hours jsonb nullable         -- [{start:'22:00',end:'07:00',tz:'Asia/Kolkata'}]
enabled     boolean default true
```

### `alert_deliveries`
```
id            bigserial PK
rule_id       FK alert_rules
signal_id     FK signals
channel       text
status        text                 -- 'queued' | 'sent' | 'failed' | 'suppressed'
provider_msg_id text
sent_at       timestamptz
error         text
```

---

## 9. Scanner Presets & Saved Filters

### `scanner_presets`
```
id          uuid PK
user_id     FK users nullable      -- null = system preset
name        text
description text
scanners    text[]                 -- scanner ids
filters     jsonb                  -- symbol/sector/liquidity filters
weights     jsonb                  -- override composite weights
timeframe   text
is_public   boolean
```

---

## 10. Backtests

### `backtests`
```
id                uuid PK
user_id           FK users
name              text
preset_id         FK scanner_presets nullable
universe          jsonb           -- criteria: exchanges, sectors, filters
timeframe         text
start_date        date
end_date          date
initial_equity    numeric(18,2)
risk_per_trade    numeric(5,3)
commission_bps    numeric(5,3)
slippage_bps      numeric(5,3)
walk_forward      jsonb nullable
status            text            -- 'queued'|'running'|'succeeded'|'failed'
metrics           jsonb           -- {win_rate, pf, cagr, sharpe, sortino, mdd, ...}
git_sha           text
created_at, finished_at
```

### `backtest_trades`
```
id            bigserial PK
backtest_id   FK backtests
symbol_id     FK symbols
scanner_id    text
side          text
entry_ts      timestamptz
entry_price   numeric(18,6)
exit_ts       timestamptz
exit_price    numeric(18,6)
qty           numeric(18,6)
r_realized    numeric(6,3)
pnl           numeric(18,2)
holding_days  int
exit_reason   text
index (backtest_id)
```

### `backtest_equity_curve`
```
backtest_id  FK backtests
ts           date
equity       numeric(18,2)
drawdown     numeric(18,2)
primary key (backtest_id, ts)
```

---

## 11. Machine Learning

### `ml_models`
```
id           uuid PK
name         text                 -- 'ranker_v1'
algo         text                 -- 'lightgbm'
version      text
trained_at   timestamptz
train_range  jsonb                -- {start,end}
metrics      jsonb
artifact_uri text                 -- 's3://...' or 'file://...'
active       boolean
```

### `ml_features_daily`
Persisted feature snapshots for training.
```
symbol_id    FK symbols
ts           date
features     jsonb
label_5d     numeric(6,3) nullable
label_10d    numeric(6,3) nullable
label_20d    numeric(6,3) nullable
primary key (symbol_id, ts)
```

### `ml_predictions`
```
signal_id    FK signals PK
model_id     FK ml_models
prob_hit     numeric(5,4)
expected_r   numeric(6,3)
features_snapshot_hash text
created_at
```

---

## 12. Provider & Quota Tracking

### `providers`
```
id          text PK              -- 'yahoo' | 'polygon' | ...
name        text
kind        text                 -- 'ohlcv' | 'fundamentals' | 'news'
quota_per_min int
quota_per_day int
enabled     boolean
```

### `provider_usage`
```
provider_id  FK providers
window_start timestamptz
calls        int
errors       int
primary key (provider_id, window_start)
```

---

## 13. Materialized Views (Dashboard)

Refreshed on `scan_run.succeeded`:

- `mv_top_breakouts_today` — top 100 by composite_score in category='pattern' AND bias='long' AND pattern∈{breakout,cup,flag,triangle}
- `mv_top_reversals_today` — top 100 by composite_score in category='reversal'
- `mv_top_double_bottoms_today`
- `mv_ema_crossovers_today`
- `mv_rsi_oversold_today`
- `mv_market_breadth` — advance/decline, %>20EMA, %>50EMA, %>200EMA per exchange

---

## 14. Indexing Strategy Summary

- Every hypertable: composite PK covers time-range scans; `ts DESC` implicit index from Timescale.
- `signals`: `(symbol_id, detected_at DESC)` for symbol page; `(composite_score DESC, detected_at DESC)` for dashboards.
- `signals`: partial index `WHERE detected_at >= now() - interval '30 days'` for hot queries.
- `alert_deliveries`: `(rule_id, sent_at DESC)` for throttling checks; use BRIN on `sent_at` for archival.
- `audit_log`: BRIN on `ts`.

## 15. Migrations

- **Alembic**. Every migration is reversible or explicitly marked one-way.
- Naming: `YYYYMMDDHHMM_slug.py`.
- CI runs `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` against a scratch DB.
- Data migrations are separate from schema migrations and run offline via management commands.
