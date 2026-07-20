"use client";

import { useState } from "react";
import Link from "next/link";
import { api, type EMATrendMatch } from "@/lib/api";
import { ScoreBadge } from "@/components/scanner/ScoreBadge";

type ScanState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; matches: EMATrendMatch[]; errorCount: number }
  | { kind: "error"; message: string };

const EMA_PRESETS = [9, 21, 50, 100, 200];

const CANDLE_LABELS: Record<string, string> = {
  hammer: "Hammer",
  bullish_engulfing: "Bullish engulfing",
  piercing_line: "Piercing line",
  bullish_marubozu: "Bullish marubozu",
};

export default function EMATrendPage() {
  const [emaPeriod, setEmaPeriod] = useState(21);
  const [provider, setProvider] = useState<"yahoo" | "synthetic">("yahoo");
  const [minProbability, setMinProbability] = useState(50);
  const [scanState, setScanState] = useState<ScanState>({ kind: "idle" });

  async function runScan(period = emaPeriod, minProb = minProbability, prov = provider) {
    setScanState({ kind: "loading" });
    try {
      const data = await api.emaTrendScan({
        ema_period: period,
        provider: prov,
        min_probability: minProb,
        limit: 50,
      });
      setScanState({
        kind: "done",
        matches: data.matches,
        errorCount: Object.keys(data.errors).length,
      });
    } catch (err) {
      setScanState({ kind: "error", message: err instanceof Error ? err.message : "Scan failed" });
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">EMA Trend Retest</h1>
        <p className="mt-1 text-sm text-muted">
          Stocks in an uptrend that just pulled back to (or through) a moving average and printed
          a bullish reversal candle there — the classic buy-the-dip-at-the-EMA swing setup.
        </p>
      </div>

      <section className="space-y-3 rounded-card border border-border bg-surface p-4">
        <div className="flex flex-wrap items-center gap-4">
          <label className="flex items-center gap-2 text-sm">
            EMA
            <select
              value={emaPeriod}
              onChange={(e) => {
                const next = Number(e.target.value);
                setEmaPeriod(next);
                runScan(next);
              }}
              className="rounded-md border border-border bg-bg px-2 py-1 text-sm text-fg outline-none focus:border-accent"
            >
              {EMA_PRESETS.map((p) => (
                <option key={p} value={p}>
                  {p} EMA
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm">
            Custom period
            <input
              type="number"
              min={3}
              max={200}
              value={emaPeriod}
              onChange={(e) => setEmaPeriod(Number(e.target.value))}
              onBlur={() => runScan()}
              onKeyDown={(e) => e.key === "Enter" && runScan()}
              className="w-20 rounded-md border border-border bg-bg px-2 py-1 text-sm text-fg outline-none focus:border-accent"
            />
          </label>
          <label className="flex items-center gap-2 text-xs text-muted">
            Min probability
            <input
              type="range"
              min={0}
              max={95}
              step={5}
              value={minProbability}
              onChange={(e) => {
                const next = Number(e.target.value);
                setMinProbability(next);
                runScan(emaPeriod, next);
              }}
            />
            <span className="font-mono text-fg">{minProbability}</span>
          </label>
          <label className="flex items-center gap-2 text-xs text-muted">
            Data
            <select
              value={provider}
              onChange={(e) => {
                const next = e.target.value as "yahoo" | "synthetic";
                setProvider(next);
                runScan(emaPeriod, minProbability, next);
              }}
              className="rounded-md border border-border bg-bg px-2 py-1 text-sm text-fg outline-none focus:border-accent"
            >
              <option value="yahoo">Live (Yahoo)</option>
              <option value="synthetic">Demo (offline)</option>
            </select>
          </label>
          <button
            type="button"
            onClick={() => runScan()}
            className="rounded-md border border-accent px-3 py-1.5 text-xs font-medium text-accent hover:bg-accent/10"
          >
            Scan
          </button>
        </div>
      </section>

      {scanState.kind === "idle" && (
        <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
          Click Scan to sweep the universe for uptrend {emaPeriod} EMA retests right now.
        </div>
      )}
      {scanState.kind === "loading" && (
        <p className="text-sm text-muted">Scanning the universe for {emaPeriod} EMA retests…</p>
      )}
      {scanState.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4 text-sm text-bear">
          {scanState.message}
        </div>
      )}
      {scanState.kind === "done" && (
        <ResultsTable
          matches={scanState.matches}
          emaPeriod={emaPeriod}
          errorCount={scanState.errorCount}
        />
      )}
    </div>
  );
}

function ResultsTable({
  matches,
  emaPeriod,
  errorCount,
}: {
  matches: EMATrendMatch[];
  emaPeriod: number;
  errorCount: number;
}) {
  if (matches.length === 0) {
    return (
      <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
        No uptrend {emaPeriod} EMA retests right now. Try a shorter EMA, a lower min probability,
        or switch data source.
        {errorCount > 0 && ` (${errorCount} symbols failed to fetch and were skipped.)`}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-card border border-border">
      <table className="w-full text-sm">
        <thead className="bg-surface text-left text-xs uppercase text-muted">
          <tr>
            <th className="px-3 py-2">Symbol</th>
            <th className="px-3 py-2">Sector</th>
            <th className="px-3 py-2">Candle</th>
            <th className="px-3 py-2">Probability</th>
            <th className="px-3 py-2 text-right">Last</th>
            <th className="px-3 py-2 text-right">EMA{emaPeriod}</th>
            <th className="px-3 py-2 text-right">Dist %</th>
            <th className="px-3 py-2 text-right">Entry / Stop / Target</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {matches.map((m) => (
            <tr key={m.symbol} className="hover:bg-surface/60">
              <td className="px-3 py-2">
                <Link
                  href={`/symbols/${encodeURIComponent(m.symbol)}`}
                  className="font-mono font-medium hover:text-accent"
                >
                  {m.symbol}
                </Link>
                <div className="text-xs text-muted">{m.name}</div>
              </td>
              <td className="px-3 py-2 text-xs text-muted">{m.sector}</td>
              <td className="px-3 py-2 text-xs">
                {CANDLE_LABELS[m.candle_pattern] ?? m.candle_pattern}
              </td>
              <td className="px-3 py-2">
                <ScoreBadge score={m.probability} />
              </td>
              <td className="px-3 py-2 text-right font-mono">{m.last_price.toFixed(2)}</td>
              <td className="px-3 py-2 text-right font-mono">{m.ema_value.toFixed(2)}</td>
              <td
                className={`px-3 py-2 text-right font-mono ${m.distance_pct >= 0 ? "text-bull" : "text-bear"}`}
              >
                {m.distance_pct >= 0 ? "+" : ""}
                {m.distance_pct.toFixed(2)}%
              </td>
              <td className="px-3 py-2 text-right font-mono text-xs">
                {m.entry.toFixed(2)} / {m.stop.toFixed(2)} / {m.target.toFixed(2)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
