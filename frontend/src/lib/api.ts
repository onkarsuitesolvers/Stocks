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

export interface PointOut {
  label: string;
  ts: string;
  index: number;
  price: number;
}

export interface TrendlineOut {
  kind: "support" | "resistance";
  slope: number;
  r_squared: number;
  touches: number;
  start: PointOut;
  end: PointOut;
}

export interface HorizontalLevelOut {
  kind: "support" | "resistance";
  price: number;
  touches: number;
  strength: number;
}

export interface ChartPatternOut {
  name: string;
  bias: string;
  status: string;
  points: PointOut[];
  neckline: number | null;
  target: number | null;
  description: string;
}

export interface HarmonicPatternOut {
  name: string;
  bias: string;
  status: string;
  points: PointOut[];
  ratios: Record<string, number>;
  prz_low: number;
  prz_high: number;
  description: string;
}

export interface TrendSummaryOut {
  direction: "uptrend" | "downtrend" | "sideways";
  ema20: number | null;
  ema50: number | null;
  ema200: number | null;
  adx: number | null;
  notes: string;
}

export interface Candle {
  ts: string;
  o: number;
  h: number;
  l: number;
  c: number;
  v: number;
}

export interface SymbolAnalysisResponse {
  symbol: string;
  timeframe: string;
  provider: string;
  as_of: string;
  last_price: number;
  candles: Candle[];
  overlays: Record<string, (number | null)[]>;
  trend: TrendSummaryOut;
  trendlines: TrendlineOut[];
  support_resistance: HorizontalLevelOut[];
  chart_patterns: ChartPatternOut[];
  harmonic_patterns: HarmonicPatternOut[];
}

export interface UniverseSymbolOut {
  symbol: string;
  name: string;
  sector: string;
}

export interface PatternDef {
  id: string;
  label: string;
  kind: "chart" | "candlestick";
  bias: "bullish" | "bearish" | "neutral";
  description: string;
  backtestable: boolean;
}

export interface PatternMatch {
  symbol: string;
  name: string;
  sector: string;
  pattern_id: string;
  bias: string;
  status: string;
  probability: number;
  last_price: number;
  neckline: number | null;
  target: number | null;
  entry: number | null;
  stop: number | null;
  description: string;
  detected_at: string;
}

export interface PatternScanResponse {
  pattern_id: string;
  match_count: number;
  matches: PatternMatch[];
  errors: Record<string, string>;
}

export interface PatternTradeOut {
  pattern_id: string;
  bias: string;
  entry_ts: string;
  entry_price: number;
  exit_ts: string;
  exit_price: number;
  shares: number;
  r_realized: number;
  pnl: number;
  bars_held: number;
  exit_reason: string;
}

export interface PatternBacktestResponse {
  symbol: string;
  pattern_id: string;
  metrics: BacktestMetrics;
  trades: PatternTradeOut[];
  equity_curve: { ts: string; equity: number }[];
}

export interface SectorStockOut {
  symbol: string;
  name: string;
  momentum_pct: number;
  last_price: number;
  score: number;
}

export interface SectorRankingOut {
  sector: string;
  avg_momentum_pct: number;
  top_stocks: SectorStockOut[];
}

export interface SectorRotationResponse {
  weeks: number;
  rankings: SectorRankingOut[];
  errors: Record<string, string>;
}

export interface EMATrendMatch {
  symbol: string;
  name: string;
  sector: string;
  ema_period: number;
  candle_pattern: string;
  probability: number;
  last_price: number;
  ema_value: number;
  distance_pct: number;
  entry: number;
  stop: number;
  target: number;
  description: string;
  detected_at: string;
}

export interface EMATrendScanResponse {
  ema_period: number;
  match_count: number;
  matches: EMATrendMatch[];
  errors: Record<string, string>;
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
  backtest: (body: {
    ticker: string;
    provider?: string;
    lookback?: number;
    scanner_ids?: string[];
  }) =>
    request<BacktestResponse>("/api/v1/backtests/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  analysis: (params: {
    ticker: string;
    provider?: string;
    timeframe?: string;
    lookback?: number;
  }) => {
    const query = new URLSearchParams();
    if (params.provider) query.set("provider", params.provider);
    query.set("timeframe", params.timeframe ?? "1d");
    query.set("lookback", String(params.lookback ?? 300));
    return request<SymbolAnalysisResponse>(
      `/api/v1/symbols/${encodeURIComponent(params.ticker)}/analysis?${query.toString()}`,
    );
  },
  symbolsUniverse: (query: string, limit = 20) => {
    const params = new URLSearchParams({ q: query, limit: String(limit) });
    return request<UniverseSymbolOut[]>(`/api/v1/symbols/universe?${params.toString()}`);
  },
  patterns: () => request<PatternDef[]>("/api/v1/patterns"),
  patternScan: (body: {
    pattern_id: string;
    provider?: string;
    timeframe?: string;
    lookback?: number;
    min_probability?: number;
    limit?: number;
  }) =>
    request<PatternScanResponse>("/api/v1/patterns/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  patternBacktest: (body: {
    ticker: string;
    pattern_id: string;
    provider?: string;
    lookback?: number;
  }) =>
    request<PatternBacktestResponse>("/api/v1/patterns/backtest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  sectorRotation: (params: { provider?: string; weeks?: number } = {}) => {
    const query = new URLSearchParams();
    if (params.provider) query.set("provider", params.provider);
    query.set("weeks", String(params.weeks ?? 2));
    return request<SectorRotationResponse>(`/api/v1/sectors/rotation?${query.toString()}`);
  },
  emaTrendScan: (body: {
    ema_period?: number;
    provider?: string;
    timeframe?: string;
    lookback?: number;
    min_probability?: number;
    limit?: number;
  }) =>
    request<EMATrendScanResponse>("/api/v1/screeners/ema-trend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
