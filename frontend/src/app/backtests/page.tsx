"use client";

import { useState } from "react";
import { api, type BacktestResponse } from "@/lib/api";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; data: BacktestResponse }
  | { kind: "error"; message: string };

export default function BacktestsPage() {
  const [ticker, setTicker] = useState("RELIANCE");
  const [lookback, setLookback] = useState(800);
  const [state, setState] = useState<State>({ kind: "idle" });

  async function run(e: React.FormEvent) {
    e.preventDefault();
    setState({ kind: "loading" });
    try {
      const data = await api.backtest({ ticker, provider: "synthetic", lookback });
      setState({ kind: "done", data });
    } catch (err) {
      setState({ kind: "error", message: err instanceof Error ? err.message : "Backtest failed" });
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Backtests</h1>
        <p className="mt-1 text-sm text-muted">
          Backtest the full scanner fleet over a symbol&apos;s history with a realistic cost model.
        </p>
      </div>

      <form
        onSubmit={run}
        className="flex flex-wrap items-end gap-3 rounded-card border border-border bg-surface p-4"
      >
        <label className="flex flex-col gap-1 text-xs text-muted">
          Ticker
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase())}
            className="w-40 rounded-md border border-border bg-bg px-3 py-1.5 text-sm text-fg outline-none focus:border-accent"
          />
        </label>
        <label className="flex flex-col gap-1 text-xs text-muted">
          Lookback (bars)
          <input
            type="number"
            min={250}
            max={5000}
            value={lookback}
            onChange={(e) => setLookback(Number(e.target.value))}
            className="w-32 rounded-md border border-border bg-bg px-3 py-1.5 text-sm text-fg outline-none focus:border-accent"
          />
        </label>
        <button
          type="submit"
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90"
        >
          Run backtest
        </button>
      </form>

      {state.kind === "loading" && <p className="text-sm text-muted">Backtesting…</p>}
      {state.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4 text-sm text-bear">
          {state.message}
        </div>
      )}
      {state.kind === "done" && <Report data={state.data} />}
    </div>
  );
}

function Report({ data }: { data: BacktestResponse }) {
  const m = data.metrics;
  const cards: { label: string; value: string }[] = [
    { label: "Trades", value: String(m.trades) },
    { label: "Win rate", value: `${(m.win_rate * 100).toFixed(0)}%` },
    { label: "Avg R", value: m.avg_r.toFixed(2) },
    { label: "Profit factor", value: m.profit_factor.toFixed(2) },
    { label: "Total return", value: `${m.total_return_pct.toFixed(1)}%` },
    { label: "Max drawdown", value: `${m.max_drawdown_pct.toFixed(1)}%` },
    { label: "Sharpe", value: m.sharpe.toFixed(2) },
    { label: "Sortino", value: m.sortino.toFixed(2) },
  ];
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {cards.map((c) => (
          <div key={c.label} className="rounded-card border border-border bg-surface p-3">
            <div className="text-xs text-muted">{c.label}</div>
            <div className="mt-1 font-mono text-lg">{c.value}</div>
          </div>
        ))}
      </div>
      <EquitySparkline points={data.equity_curve.map((p) => p.equity)} />
      <p className="text-xs text-muted">
        {data.trades.length} trades over the tested window · {data.symbol}
      </p>
    </div>
  );
}

function EquitySparkline({ points }: { points: number[] }) {
  if (points.length < 2) return null;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const span = max - min || 1;
  const w = 600;
  const h = 120;
  const path = points
    .map((p, i) => {
      const x = (i / (points.length - 1)) * w;
      const y = h - ((p - min) / span) * h;
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const up = points[points.length - 1]! >= points[0]!;
  return (
    <div className="rounded-card border border-border bg-surface p-3">
      <div className="mb-2 text-xs text-muted">Equity curve</div>
      <svg viewBox={`0 0 ${w} ${h}`} className="h-32 w-full" preserveAspectRatio="none">
        <path
          d={path}
          fill="none"
          stroke={up ? "rgb(var(--bull))" : "rgb(var(--bear))"}
          strokeWidth={2}
        />
      </svg>
    </div>
  );
}
