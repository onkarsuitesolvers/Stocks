"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api, type SymbolAnalysisResponse } from "@/lib/api";
import { AnalysisChart } from "@/components/symbols/AnalysisChart";
import { MovingAverageControls } from "@/components/symbols/MovingAverageControls";
import { ChartPatternList, HarmonicPatternList } from "@/components/symbols/PatternPanel";
import { SymbolCombobox } from "@/components/symbols/SymbolCombobox";

type State =
  | { kind: "loading" }
  | { kind: "done"; data: SymbolAnalysisResponse }
  | { kind: "error"; message: string };

const TREND_LABEL: Record<string, string> = {
  uptrend: "Uptrend",
  downtrend: "Downtrend",
  sideways: "Sideways",
};

export default function SymbolAnalysisPage() {
  const params = useParams<{ ticker: string }>();
  const router = useRouter();
  const ticker = decodeURIComponent(params.ticker).toUpperCase();
  const [timeframe, setTimeframe] = useState("1d");
  const [selectedMAs, setSelectedMAs] = useState<number[]>([20, 50, 200]);
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    setState({ kind: "loading" });
    api
      .analysis({ ticker, provider: "yahoo", timeframe, lookback: 300 })
      .then((data) => {
        if (!cancelled) setState({ kind: "done", data });
      })
      .catch((err) => {
        if (!cancelled) {
          setState({
            kind: "error",
            message: err instanceof Error ? err.message : "Failed to load analysis",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [ticker, timeframe]);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{ticker}</h1>
          <p className="mt-1 text-sm text-muted">
            Live technical analysis — trend, trendlines, support/resistance, chart & harmonic
            patterns.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <SymbolCombobox
            className="w-64"
            placeholder="Switch stock…"
            onSelect={(item) => router.push(`/symbols/${encodeURIComponent(item.symbol)}`)}
          />
          <select
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
            className="rounded-md border border-border bg-bg px-2 py-1.5 text-sm text-fg outline-none focus:border-accent"
          >
            <option value="1d">Daily</option>
            <option value="1w">Weekly</option>
            <option value="1M">Monthly</option>
          </select>
        </div>
      </div>

      {state.kind === "loading" && <p className="text-sm text-muted">Loading live data…</p>}
      {state.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4 text-sm text-bear">
          {state.message}. Yahoo tickers on NSE/BSE need the exchange suffix, e.g. RELIANCE.NS.
        </div>
      )}
      {state.kind === "done" && (
        <Analysis data={state.data} selectedMAs={selectedMAs} onMAsChange={setSelectedMAs} />
      )}
    </div>
  );
}

function Analysis({
  data,
  selectedMAs,
  onMAsChange,
}: {
  data: SymbolAnalysisResponse;
  selectedMAs: number[];
  onMAsChange: (next: number[]) => void;
}) {
  const trendCls =
    data.trend.direction === "uptrend"
      ? "text-bull"
      : data.trend.direction === "downtrend"
        ? "text-bear"
        : "text-muted";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-4 rounded-card border border-border bg-surface p-4 text-sm">
        <span className="font-mono text-lg">{data.last_price.toFixed(2)}</span>
        <span className={`font-medium ${trendCls}`}>
          {TREND_LABEL[data.trend.direction] ?? data.trend.direction}
        </span>
        <span className="text-muted">{data.trend.notes}</span>
        <span className="ml-auto text-xs text-muted">
          Live · {data.provider} · as of {new Date(data.as_of).toLocaleString()}
        </span>
      </div>

      <div className="rounded-card border border-border bg-surface p-2">
        <div className="flex flex-wrap items-center justify-between gap-2 p-2">
          <MovingAverageControls selected={selectedMAs} onChange={onMAsChange} />
        </div>
        <AnalysisChart data={data} selectedMAs={selectedMAs} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section>
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">
            Chart patterns <span className="normal-case text-muted">(forming only)</span>
          </h2>
          <ChartPatternList patterns={data.chart_patterns} />
        </section>
        <section>
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">
            Harmonic patterns <span className="normal-case text-muted">(forming only)</span>
          </h2>
          <HarmonicPatternList patterns={data.harmonic_patterns} />
        </section>
      </div>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">
          Support / resistance
        </h2>
        <div className="overflow-x-auto rounded-card border border-border">
          <table className="w-full text-sm">
            <thead className="bg-bg text-left text-xs uppercase text-muted">
              <tr>
                <th className="px-3 py-2">Kind</th>
                <th className="px-3 py-2 text-right">Price</th>
                <th className="px-3 py-2 text-right">Touches</th>
                <th className="px-3 py-2 text-right">Strength</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {data.support_resistance.map((lvl, i) => (
                <tr key={i}>
                  <td
                    className={`px-3 py-2 capitalize ${lvl.kind === "resistance" ? "text-bear" : "text-bull"}`}
                  >
                    {lvl.kind}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{lvl.price.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right font-mono">{lvl.touches}</td>
                  <td className="px-3 py-2 text-right font-mono">{lvl.strength.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
