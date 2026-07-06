"use client";

import { useState } from "react";
import { api, type ScanResponse } from "@/lib/api";
import { ScoreBadge } from "@/components/scanner/ScoreBadge";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; data: ScanResponse }
  | { kind: "error"; message: string };

export default function ScannerPage() {
  const [ticker, setTicker] = useState("RELIANCE");
  const [lookback, setLookback] = useState(450);
  const [mlRank, setMlRank] = useState(true);
  const [mtf, setMtf] = useState(true);
  const [state, setState] = useState<State>({ kind: "idle" });

  async function runScan(e: React.FormEvent) {
    e.preventDefault();
    setState({ kind: "loading" });
    try {
      const data = await api.scan({
        ticker,
        provider: "synthetic",
        lookback,
        ml_rank: mlRank,
        multi_timeframe: mtf,
      });
      setState({ kind: "done", data });
    } catch (err) {
      setState({ kind: "error", message: err instanceof Error ? err.message : "Scan failed" });
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Scanner</h1>
        <p className="mt-1 text-sm text-muted">
          Run the scanner engine on a symbol. Uses the offline synthetic provider so it works
          without market data credentials.
        </p>
      </div>

      <form
        onSubmit={runScan}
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
            min={60}
            max={5000}
            value={lookback}
            onChange={(e) => setLookback(Number(e.target.value))}
            className="w-32 rounded-md border border-border bg-bg px-3 py-1.5 text-sm text-fg outline-none focus:border-accent"
          />
        </label>
        <label className="flex items-center gap-2 text-xs text-muted">
          <input type="checkbox" checked={mlRank} onChange={(e) => setMlRank(e.target.checked)} />
          ML rank
        </label>
        <label className="flex items-center gap-2 text-xs text-muted">
          <input type="checkbox" checked={mtf} onChange={(e) => setMtf(e.target.checked)} />
          Multi-timeframe
        </label>
        <button
          type="submit"
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90"
        >
          Run scan
        </button>
      </form>

      {state.kind === "loading" && <p className="text-sm text-muted">Scanning…</p>}
      {state.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4 text-sm text-bear">
          {state.message}
        </div>
      )}
      {state.kind === "done" && <Results data={state.data} />}
    </div>
  );
}

function Results({ data }: { data: ScanResponse }) {
  if (data.signal_count === 0) {
    return (
      <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
        No signals for {data.symbol} on this bar. Scanners fire on precise last-bar conditions — try
        a different ticker or lookback.
      </div>
    );
  }
  return (
    <div className="overflow-x-auto rounded-card border border-border">
      <table className="w-full text-sm">
        <thead className="bg-surface text-left text-xs uppercase text-muted">
          <tr>
            <th className="px-3 py-2">Score</th>
            <th className="px-3 py-2">Scanner</th>
            <th className="px-3 py-2">Bias</th>
            <th className="px-3 py-2">ML</th>
            <th className="px-3 py-2 text-right">Entry</th>
            <th className="px-3 py-2 text-right">Stop</th>
            <th className="px-3 py-2 text-right">T1</th>
            <th className="px-3 py-2 text-right">R:R</th>
            <th className="px-3 py-2">Why</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {data.signals.map((s, i) => {
            const t1 = s.levels.targets[0];
            return (
              <tr key={`${s.scanner_id}-${i}`} className="hover:bg-surface/60">
                <td className="px-3 py-2">
                  <ScoreBadge score={s.composite_score} />
                </td>
                <td className="px-3 py-2 font-mono text-xs">{s.scanner_id}</td>
                <td className="px-3 py-2">
                  <span className={s.bias === "long" ? "text-bull" : "text-bear"}>{s.bias}</span>
                </td>
                <td className="px-3 py-2 font-mono text-xs text-muted">
                  {s.ml_confidence?.toFixed(2) ?? "—"}
                </td>
                <td className="px-3 py-2 text-right font-mono">
                  {s.levels.entry.price.toFixed(2)}
                </td>
                <td className="px-3 py-2 text-right font-mono">{s.levels.stop.price.toFixed(2)}</td>
                <td className="px-3 py-2 text-right font-mono">{t1 ? t1.price.toFixed(2) : "—"}</td>
                <td className="px-3 py-2 text-right font-mono">{t1?.rr?.toFixed(1) ?? "—"}</td>
                <td className="max-w-md px-3 py-2 text-xs text-muted">{s.narrative_short}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
