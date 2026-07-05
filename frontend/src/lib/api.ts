/**
 * Minimal typed API client for the SwingScan backend.
 *
 * Phase 0 covers the system + v1 meta endpoints. As the OpenAPI schema grows,
 * `src/types/api.ts` will be generated from it and these hand-written types
 * replaced by generated ones (see scripts/generate-types.ts).
 */

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

export interface VersionInfo {
  name: string;
  version: string;
  environment: string;
  git_sha: string;
}

export interface ApiMeta {
  version: string;
  resource_groups: string[];
}

export interface ApiError {
  code: string;
  message: string;
  details: Record<string, unknown>;
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, error: ApiError) {
    super(error.message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = error.code;
    this.details = error.details;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { Accept: "application/json", ...init?.headers },
  });

  if (!res.ok) {
    let body: { error?: ApiError } = {};
    try {
      body = (await res.json()) as { error?: ApiError };
    } catch {
      // non-JSON error body — fall through to a generic error
    }
    throw new ApiClientError(
      res.status,
      body.error ?? { code: "unknown", message: res.statusText, details: {} },
    );
  }

  return (await res.json()) as T;
}

export interface Level {
  kind: string;
  price: number;
  seq: number;
  rr: number | null;
  rationale: string;
}

export interface SignalScores {
  trend: number;
  momentum: number;
  pattern: number;
  volume: number;
  breakout: number;
  risk: number;
  reward: number;
  overall: number;
}

export interface Signal {
  symbol: string;
  scanner_id: string;
  category: string;
  bias: string;
  timeframe: string;
  detected_at: string;
  confidence: number;
  ml_confidence: number | null;
  composite_score: number;
  patterns: { pattern_id: string; strength: number }[];
  levels: { entry: Level; stop: Level; targets: Level[] };
  scores: SignalScores | null;
  narrative_short: string;
  narrative_long: string;
  expected_holding_days: number | null;
  extra: Record<string, unknown>;
}

export interface ScanResponse {
  symbol: string;
  timeframe: string;
  signal_count: number;
  signals: Signal[];
  errors: Record<string, string>;
}

export interface Scanner {
  id: string;
  category: string;
  version: string;
  lookback_bars: number;
}

export interface BacktestMetrics {
  trades: number;
  win_rate: number;
  avg_r: number;
  profit_factor: number;
  total_return_pct: number;
  max_drawdown_pct: number;
  sharpe: number;
  sortino: number;
  cagr: number;
}

export interface BacktestResponse {
  symbol: string;
  metrics: BacktestMetrics;
  trades: {
    scanner_id: string;
    bias: string;
    entry_ts: string;
    exit_ts: string;
    r_realized: number;
    pnl: number;
    exit_reason: string;
  }[];
  equity_curve: { ts: string; equity: number }[];
}

export const api = {
  version: () => request<VersionInfo>("/version"),
  meta: () => request<ApiMeta>("/api/v1/meta"),
  healthz: () => request<{ status: string }>("/healthz"),
  scanners: () => request<Scanner[]>("/api/v1/scan/scanners"),
  scan: (body: {
    ticker: string;
    provider?: string;
    timeframe?: string;
    lookback?: number;
    min_score?: number;
    ml_rank?: boolean;
    multi_timeframe?: boolean;
  }) =>
    request<ScanResponse>("/api/v1/scan/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  backtest: (body: { ticker: string; provider?: string; lookback?: number }) =>
    request<BacktestResponse>("/api/v1/backtests/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
