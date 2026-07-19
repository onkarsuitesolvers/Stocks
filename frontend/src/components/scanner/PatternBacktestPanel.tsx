"use client";

import { useEffect, useState } from "react";
import { api, type BacktestMetrics, type PatternDef } from "@/lib/api";
import { EquitySparkline } from "@/components/scanner/EquitySparkline";

interface Result {
  metrics: BacktestMetrics;
  equityCurve: { ts: string; equity: number }[];
  tradeCount: number;
}

type State =
  | { kind: "loading" }
  | { kind: "done"; result: Result }
  | { kind: "error"; message: string };

export function PatternBacktestPanel({
  symbol,
  patternDef,
  provider,
}: {
  symbol: string;
  patternDef: PatternDef;
  provider: string;
}) {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    setState({ kind: "loading" });

    async function run() {
      try {
        if (patternDef.kind === "candlestick") {
          // Candlestick pattern ids match their registered scanner id 1:1
          // (see backend swingscan.engine.pattern_catalog).
          const data = await api.backtest({
            ticker: symbol,
            provider,
            lookback: 800,
            scanner_ids: [patternDef.id],
          });
          if (!cancelled) {
            setState({
              kind: "done",
              result: {
                metrics: data.metrics,
                equityCurve: data.equity_curve,
                tradeCount: data.trades.length,
              },
            });
          }
          return;
        }
        const data = await api.patternBacktest({
          ticker: symbol,
          pattern_id: patternDef.id,
          provider,
          lookback: 800,
        });
        if (!cancelled) {
          setState({
            kind: "done",
            result: {
              metrics: data.metrics,
              equityCurve: data.equity_curve,
              tradeCount: data.trades.length,
            },
          });
        }
      } catch (err) {
        if (!cancelled) {
          setState({
            kind: "error",
            message: err instanceof Error ? err.message : "Backtest failed",
          });
        }
      }
    }

    void run();
    return () => {
      cancelled = true;
    };
  }, [symbol, patternDef, provider]);

  if (state.kind === "loading") {
    return (
      <p className="p-3 text-xs text-muted">
        Backtesting {symbol} on {patternDef.label}…
      </p>
    );
  }
  if (state.kind === "error") {
    return <p className="p-3 text-xs text-bear">{state.message}</p>;
  }

  const m = state.result.metrics;
  const cards: { label: string; value: string }[] = [
    { label: "Trades", value: String(m.trades) },
    { label: "Win rate", value: `${(m.win_rate * 100).toFixed(0)}%` },
    { label: "Avg R", value: m.avg_r.toFixed(2) },
    { label: "Profit factor", value: m.profit_factor.toFixed(2) },
    { label: "Total return", value: `${m.total_return_pct.toFixed(1)}%` },
    { label: "Max drawdown", value: `${m.max_drawdown_pct.toFixed(1)}%` },
  ];

  return (
    <div className="space-y-3 p-3">
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
        {cards.map((c) => (
          <div key={c.label} className="rounded-md border border-border bg-surface p-2">
            <div className="text-[10px] uppercase text-muted">{c.label}</div>
            <div className="mt-0.5 font-mono text-sm">{c.value}</div>
          </div>
        ))}
      </div>
      {state.result.equityCurve.length > 1 ? (
        <EquitySparkline points={state.result.equityCurve.map((p) => p.equity)} />
      ) : (
        <p className="text-xs text-muted">
          Not enough historical occurrences of this pattern on {symbol} to chart an equity curve.
        </p>
      )}
    </div>
  );
}
