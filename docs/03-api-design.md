# 03 — API Design

## 1. Conventions

- **Base URL**: `/api/v1`
- **Auth**: `Authorization: Bearer <jwt>` for user endpoints; `X-Api-Key: <key>` for programmatic access via `api_keys`.
- **Content type**: `application/json` requests and responses. Time is ISO-8601 UTC (`2026-07-05T09:15:00Z`) unless a field is explicitly a `Date`.
- **Pagination**: cursor-based. Every list endpoint accepts `?limit=` (default 50, max 200) and `?cursor=` (opaque). Responses include `next_cursor` (or `null`).
- **Sorting**: `?sort=field` and `?order=asc|desc`; multiple sorts as `?sort=score,detected_at`.
- **Filtering**: query-string filters documented per endpoint; complex filters via `POST /search` variants that accept a JSON DSL.
- **Errors**: single shape.
  ```json
  { "error": { "code": "signal_not_found", "message": "…", "details": {} } }
  ```
- **Rate limiting**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` headers. 429 with `Retry-After` on exhaustion.
- **Versioning**: additive changes only in v1; breaking changes bump to `/api/v2`. Deprecated fields keep working for 6 months with `Deprecation` header.
- **Idempotency**: `POST` endpoints that create side effects accept `Idempotency-Key`.

## 2. Resource Map (Summary)

| Group        | Resources                                                     |
|--------------|---------------------------------------------------------------|
| auth         | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me` |
| symbols      | `/symbols`, `/symbols/{id}`, `/symbols/{id}/chart`, `/symbols/{id}/indicators`, `/symbols/{id}/patterns`, `/symbols/{id}/levels`, `/symbols/{id}/news` |
| scan         | `/scan/runs`, `/scan/runs/{id}`, `/scan/runs/latest`, `/scan/results`, `/scan/results/{id}`, `/scan/scanners`, `/scan/presets` |
| dashboard    | `/dashboard/overview`, `/dashboard/breakouts`, `/dashboard/reversals`, `/dashboard/double-bottoms`, `/dashboard/crossovers`, `/dashboard/rsi-oversold`, `/dashboard/breadth` |
| watchlists   | `/watchlists`, `/watchlists/{id}`, `/watchlists/{id}/items` |
| portfolios   | `/portfolios`, `/portfolios/{id}`, `/portfolios/{id}/positions`, `/portfolios/{id}/trades` |
| alerts       | `/alerts/rules`, `/alerts/rules/{id}`, `/alerts/deliveries` |
| backtests    | `/backtests`, `/backtests/{id}`, `/backtests/{id}/trades`, `/backtests/{id}/equity-curve` |
| ml           | `/ml/models`, `/ml/predictions/{signal_id}` |
| notes        | `/notes`, `/notes/{id}` |
| journal      | `/journal`, `/journal/{id}` |
| admin        | `/admin/providers`, `/admin/runs`, `/admin/users` |
| ws           | `/ws/signals`, `/ws/prices/{symbol_id}` |

## 3. Auth

### `POST /auth/register`
```json
{ "email":"a@b.com", "password":"…", "tz":"Asia/Kolkata" }
```
→ `201 { "user_id":"uuid", "email":"…" }`

### `POST /auth/login`
```json
{ "email":"a@b.com", "password":"…", "totp":"123456" }
```
→ `200 { "access_token":"…", "refresh_token":"…", "expires_in":900 }`

### `POST /auth/refresh`
```json
{ "refresh_token":"…" }
```
→ `200 { "access_token":"…", "expires_in":900 }`

### `POST /auth/logout`
Revokes the current refresh token. `204`.

### `GET /auth/me`
→ `200 { "id","email","role","plan","tz","settings":{…} }`

## 4. Symbols

### `GET /symbols`
Filters: `?exchange=NSE&sector=IT&market_cap=large&q=RELI&is_active=true`

Response items:
```json
{
  "id": 12345,
  "ticker": "RELIANCE",
  "name": "Reliance Industries",
  "exchange": "NSE",
  "sector": "Energy",
  "industry": "Oil & Gas — Integrated",
  "market_cap_bucket": "large",
  "avg_daily_volume": 8123456
}
```

### `GET /symbols/{id}`
Adds fundamentals, listing date, alias table, and a small `stats` block (52w high/low, ADR%, beta).

### `GET /symbols/{id}/chart?timeframe=1d&from=…&to=…&adjust=split_div`
Returns OHLCV plus **overlays** the UI needs to render without a second call:
```json
{
  "timeframe": "1d",
  "candles": [{ "ts":"…", "o":.. ,"h":.. ,"l":.. ,"c":.. ,"v":.. }, …],
  "overlays": {
    "ema": { "20": [..], "50": [..], "200": [..] },
    "bb":  { "upper":[..], "middle":[..], "lower":[..] },
    "vwap":[..],
    "supertrend":[..]
  },
  "levels": [ { "kind":"support", "price":2450.5, "strength":0.82 }, … ],
  "trendlines": [ { "kind":"resistance", "p1":{"ts":"…","price":..}, "p2":{"ts":"…","price":..}, "slope":.. } ],
  "annotations": [ { "kind":"pattern", "pattern_id":"double_bottom", "pivots":[…], "neckline":{…} } ]
}
```

### `GET /symbols/{id}/indicators?timeframe=1d`
Latest indicator snapshot only — full history via `chart`.

### `GET /symbols/{id}/patterns?timeframe=1d&from=…&to=…`
Detected patterns for the symbol on the timeframe.

### `GET /symbols/{id}/levels?timeframe=1d`
Support/resistance + supply/demand zones + pivots.

### `GET /symbols/{id}/news?limit=20`
Best-effort; returns `[]` if no news provider configured.

## 5. Scan Endpoints

### `GET /scan/scanners`
Registry snapshot.
```json
[
  {
    "id": "double_bottom_v2",
    "name": "Double Bottom",
    "category": "reversal",
    "version": "2.1.0",
    "parameters_schema": { … JSON Schema … },
    "default_params": { "tolerance_pct": 1.5, "min_bars_between": 10 }
  }
]
```

### `GET /scan/presets`
System + user presets.

### `POST /scan/presets`
Create a preset. Body: preset payload (scanners, filters, weights, timeframe).

### `GET /scan/runs?limit=…&status=…`
List recent scan runs.

### `GET /scan/runs/latest?timeframe=1d&exchange=NSE`
Pointer to the most recent successful run.
```json
{ "id":"uuid", "started_at":"…", "finished_at":"…", "signals_count": 2140 }
```

### `GET /scan/runs/{id}`
Full run summary + per-scanner stats.

### `GET /scan/results?run_id=…&scanner=…&pattern=…&min_score=70&bias=long&sector=IT&sort=score&order=desc`
Primary "give me today's signals" endpoint. Response items:
```json
{
  "id": "sig-uuid",
  "symbol": { "id":..,"ticker":"RELIANCE","name":".." },
  "scanner_id": "double_bottom_v2",
  "patterns": ["double_bottom","bullish_engulfing"],
  "bias": "long",
  "timeframe": "1d",
  "detected_at": "2026-07-04T10:00:00Z",
  "confidence": 0.87,
  "ml_confidence": 0.71,
  "composite_score": 84,
  "scores": { "trend":75, "momentum":72, "pattern":88, "volume":80, "breakout":81, "risk":78, "reward":83, "overall":84 },
  "levels": {
    "entry":  { "price": 2510.0, "rationale":"Close above neckline" },
    "stop":   { "price": 2465.0, "rationale":"ATR·1.5 below entry" },
    "targets":[
      { "seq":1, "price": 2620.0, "rr": 2.4 },
      { "seq":2, "price": 2705.0, "rr": 4.3 },
      { "seq":3, "price": 2810.0, "rr": 6.6 }
    ]
  },
  "expected_holding_days": 12,
  "narrative_short": "Double bottom breakout at neckline with above-average volume…",
  "narrative_long":  "…"
}
```

### `GET /scan/results/{id}`
As above, plus the frozen indicator snapshot and full pattern anchors.

### `POST /scan/results/search`
Advanced filter DSL for programmatic clients.

### `POST /scan/adhoc`
Run a scan on demand against a user-provided symbol list or preset. Body:
```json
{
  "preset_id": "uuid",
  "symbols": [123,456],
  "timeframe": "1d"
}
```
→ `202 { "run_id":"…" }`. Progress via `/scan/runs/{id}` or WS.

## 6. Dashboard

### `GET /dashboard/overview`
Composite market snapshot: breadth, top 5 breakouts, top 5 reversals, top volume, EMA crossovers, RSI oversold, and the latest run pointer.

### `GET /dashboard/breakouts?limit=50&exchange=NSE`
Materialized-view read.

### `GET /dashboard/reversals?limit=50`

### `GET /dashboard/double-bottoms?limit=50`

### `GET /dashboard/crossovers?limit=50&type=golden|death|ema5x9|ema9x20|ema20x50`

### `GET /dashboard/rsi-oversold?limit=50`

### `GET /dashboard/breadth?exchange=NSE&days=60`

## 7. Watchlists

### `GET /watchlists`
### `POST /watchlists`  `{ "name":"Momentum" }`
### `GET /watchlists/{id}`
### `PATCH /watchlists/{id}`
### `DELETE /watchlists/{id}`
### `POST /watchlists/{id}/items`  `{ "symbol_id":123, "note":"post-earnings watch" }`
### `DELETE /watchlists/{id}/items/{symbol_id}`

## 8. Portfolios & Trades

### `GET /portfolios`
### `POST /portfolios`
### `GET /portfolios/{id}` — equity, PnL, exposure, open positions.
### `POST /portfolios/{id}/positions`
```json
{ "symbol_id":123, "side":"long", "qty":100, "avg_entry":2510.0,
  "stop":2465.0, "target":2620.0, "signal_id":"sig-uuid" }
```
### `PATCH /portfolios/{id}/positions/{position_id}`
### `POST /portfolios/{id}/positions/{position_id}/close`
### `POST /portfolios/{id}/trades`  — add a fill.
### `GET /portfolios/{id}/trades`

## 9. Alerts

### `GET /alerts/rules`
### `POST /alerts/rules`
```json
{
  "name": "Big NSE Breakouts",
  "filter": {
    "exchange": "NSE",
    "scanner_id_in": ["cup_handle","ascending_triangle","double_bottom_v2"],
    "min_composite_score": 80,
    "min_ml_confidence": 0.6,
    "sectors_in": ["IT","Banks"]
  },
  "channels": ["email","telegram"],
  "throttle_seconds": 7200,
  "quiet_hours": [{"start":"22:00","end":"07:00","tz":"Asia/Kolkata"}]
}
```
### `PATCH /alerts/rules/{id}`
### `DELETE /alerts/rules/{id}`
### `GET /alerts/deliveries?limit=…&status=…`

## 10. Backtests

### `POST /backtests`
```json
{
  "name": "DB v2 on NSE Large-caps",
  "preset_id": "uuid",
  "universe": { "exchanges":["NSE"], "market_cap":["large"] },
  "timeframe": "1d",
  "start_date": "2020-01-01",
  "end_date":   "2026-06-30",
  "initial_equity": 1000000,
  "risk_per_trade": 1.0,
  "commission_bps": 3,
  "slippage_bps": 5,
  "walk_forward": { "train_months": 24, "test_months": 3, "step_months": 3 }
}
```
→ `202 { "id":"uuid" }`.

### `GET /backtests/{id}` — status, metrics.
### `GET /backtests/{id}/trades?limit=…`
### `GET /backtests/{id}/equity-curve`
### `GET /backtests/{id}/report` — HTML/PDF export URL.

## 11. Machine Learning

### `GET /ml/models` — list active models and version pins.
### `GET /ml/predictions/{signal_id}` — prob_hit, expected R, feature contributions (SHAP-like top-5).

## 12. Notes & Journal

Straightforward CRUD (`GET/POST/PATCH/DELETE`) on `/notes` and `/journal`. Journal accepts markdown, tags, and links back to signals or positions.

## 13. Admin

### `GET /admin/providers` — quotas, error rates, kill switch.
### `POST /admin/providers/{id}/toggle`
### `GET /admin/runs?type=ingest|scan&limit=…`
### `POST /admin/runs/{id}/retry` — for failed batches only.
### `GET /admin/users?query=…`
### `POST /admin/users/{id}/impersonate` — issues a short-lived scoped token; audit-logged.

## 14. WebSocket

Connection: `wss://…/ws?token=<jwt>`. Client subscribes to channels:

```
{ "op": "subscribe", "channels": ["signals","prices:12345"] }
```

Server messages:
```
{ "channel":"signals", "event":"created", "data": <signal> }
{ "channel":"signals", "event":"scan_run.progress", "data": { "run_id":"…","done":840,"total":2000 } }
{ "channel":"prices:12345", "event":"tick", "data": { "ts":"…","last":2510.6,"volume":..,"bid":..,"ask":.. } }
```

Server enforces per-connection channel limits and per-user QPS.

## 15. Server-Sent Events

For clients that can't run WebSocket, `GET /events?channels=signals` streams the same payloads as SSE.

## 16. OpenAPI

`GET /openapi.json` returns the FastAPI-generated schema. `GET /docs` serves Swagger UI (auth-gated in prod), `GET /redoc` serves ReDoc. Every endpoint has a Pydantic model on request and response — no free-form dicts in the schema.

## 17. Error Catalogue

Selected `error.code` values (non-exhaustive): `invalid_credentials`, `token_expired`, `token_revoked`, `permission_denied`, `rate_limited`, `not_found`, `conflict`, `validation_failed`, `symbol_not_active`, `provider_unavailable`, `scan_run_incomplete`, `backtest_still_running`, `alert_channel_not_configured`, `ml_model_unavailable`, `feature_flag_disabled`.

## 18. Backwards Compatibility Policy

- Additive fields never break clients.
- Removals require a 6-month deprecation window, `Deprecation` and `Sunset` headers, and an entry in `CHANGELOG.md`.
- Enum extensions are non-breaking; clients must ignore unknown values.
