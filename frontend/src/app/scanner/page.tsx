"use client";

import { useState } from "react";
import { api, ApiClientError, type ScanResponse } from "@/lib/api";
import { ScoreBadge } from "@/components/scanner/ScoreBadge";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; data: ScanResponse }
  | { kind: "error"; message: string; hint?: string };

const EXAMPLE_TICKERS = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "AAPL"];

function describeError(err: unknown): { message: string; hint?: string } {
  if (err instanceof ApiClientError) {
    if (err.status === 404 || /no symbol|no data/i.test(err.message)) {
      return {
        message: err.message,
        hint: "Check the spelling, or add an exchange suffix yourself — e.g. RELIANCE.NS (NSE), RELIANCE.BO (BSE), or AAPL for US tickers.",
      };
    }
    if (err.status === 429 || /rate limit/i.test(err.message)) {
      return {
        message: err.message,
        hint: "Yahoo is throttling requests right now — wait a few seconds and try again.",
      };
    }
    return { message: err.message };
  }
  return { message: err instanceof Error ? err.message : "Scan failed" };
}

export default function ScannerPage() {
  const [ticker, setTicker] = useState("RELIANCE");
  const [lookback, setLookback] = useState(450);
  const [mlRank, setMlRank] = useState(true);
  const [mtf, setMtf] = useState(true);
  const [state, setState] = useState<State>({ kind: "idle" });

  const isLoading = state.kind === "loading";

  async function runScan(e: React.FormEvent) {
    e.preventDefault();
    if (!ticker.trim()) return;
    setState({ kind: "loading" });
    try {
      const data = await api.scan({
        ticker: ticker.trim(),
        provider: "yahoo",
        lookback,
        ml_rank: mlRank,
        multi_timeframe: mtf,
      });
      setState({ kind: "done", data });
    } catch (err) {
      setState({ kind: "error", ...describeError(err) });
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Scanner</h1>
        <p className="mt-1 text-sm text-muted">
          Run the scanner engine on a symbol using live Yahoo Finance data — no API key required.
        </p>
      </div>

      <form
        onSubmit={runScan}
        className="rounded-card border border-border bg-surface p-4 shadow-sm sm:p-5"
      >
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
            Ticker
            <input
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              placeholder="RELIANCE"
              spellCheck={false}
              className="w-44 rounded-md border border-border bg-bg px-3 py-2 font-mono text-sm text-fg outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/20"
            />
          </label>

          <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
            Lookback (bars)
            <input
              type="number"
              min={60}
              max={5000}
              value={lookback}
              onChange={(e) => setLookback(Number(e.target.value))}
              className="w-28 rounded-md border border-border bg-bg px-3 py-2 text-sm text-fg outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/20"
            />
          </label>

          <div className="flex items-center gap-3 pb-2">
            <ToggleChip label="ML rank" checked={mlRank} onChange={setMlRank} />
            <ToggleChip label="Multi-timeframe" checked={mtf} onChange={setMtf} />
          </div>

          <button
            type="submit"
            disabled={isLoading || !ticker.trim()}
            className="ml-auto inline-flex items-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isLoading && <Spinner />}
            {isLoading ? "Scanning…" : "Run scan"}
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs text-muted">
          <span>Try:</span>
          {EXAMPLE_TICKERS.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTicker(t)}
              className="rounded-full border border-border px-2 py-0.5 font-mono transition-colors hover:border-accent hover:text-accent"
            >
              {t}
            </button>
          ))}
        </div>
      </form>

      {state.kind === "idle" && (
        <div className="rounded-card border border-dashed border-border p-8 text-center text-sm text-muted">
          Enter a ticker and run a scan to see signals — bare NSE symbols like{" "}
          <code className="font-mono text-fg">RELIANCE</code> resolve automatically.
        </div>
      )}

      {state.kind === "loading" && <ResultsSkeleton />}

      {state.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4">
          <p className="text-sm font-medium text-bear">{state.message}</p>
          {state.hint && <p className="mt-1.5 text-xs text-muted">{state.hint}</p>}
        </div>
      )}

      {state.kind === "done" && <Results data={state.data} />}
    </div>
  );
}

function ToggleChip({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      aria-pressed={checked}
      className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
        checked
          ? "border-accent/40 bg-accent/15 text-accent"
          : "border-border bg-bg text-muted hover:text-fg"
      }`}
    >
      {label}
    </button>
  );
}

function Spinner() {
  return (
    <svg
      className="h-3.5 w-3.5 animate-spin text-white"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 0 1 8-8V0C5.373 0 0 5.373 0 12h4Z"
      />
    </svg>
  );
}

function ResultsSkeleton() {
  return (
    <div className="overflow-hidden rounded-card border border-border">
      <div className="h-9 bg-surface" />
      <div className="divide-y divide-border">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="flex items-center gap-4 px-3 py-3">
            <div className="h-5 w-12 animate-pulse rounded bg-surface" />
            <div className="h-4 w-24 animate-pulse rounded bg-surface" />
            <div className="h-4 w-16 animate-pulse rounded bg-surface" />
            <div className="ml-auto h-4 w-40 animate-pulse rounded bg-surface" />
          </div>
        ))}
      </div>
    </div>
  );
}

function Results({ data }: { data: ScanResponse }) {
  const errorEntries = Object.entries(data.errors ?? {});

  if (data.signal_count === 0) {
    return (
      <div className="space-y-3">
        <SummaryBar data={data} />
        <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
          No signals for {data.symbol} on this bar. Scanners fire on precise last-bar conditions —
          try a different ticker or lookback.
        </div>
        {errorEntries.length > 0 && <ScannerErrors entries={errorEntries} />}
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <SummaryBar data={data} />
      <div className="overflow-x-auto rounded-card border border-border">
        <table className="w-full text-sm">
          <thead className="bg-surface text-left text-xs uppercase tracking-wide text-muted">
            <tr>
              <th className="px-3 py-2.5">Score</th>
              <th className="px-3 py-2.5">Scanner</th>
              <th className="px-3 py-2.5">Bias</th>
              <th className="px-3 py-2.5">ML</th>
              <th className="px-3 py-2.5 text-right">Entry</th>
              <th className="px-3 py-2.5 text-right">Stop</th>
              <th className="px-3 py-2.5 text-right">T1</th>
              <th className="px-3 py-2.5 text-right">R:R</th>
              <th className="px-3 py-2.5">Why</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {data.signals.map((s, i) => {
              const t1 = s.levels.targets[0];
              return (
                <tr key={`${s.scanner_id}-${i}`} className="transition-colors hover:bg-surface/60">
                  <td className="px-3 py-2.5">
                    <ScoreBadge score={s.composite_score} />
                  </td>
                  <td className="px-3 py-2.5 font-mono text-xs">{s.scanner_id}</td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`inline-flex items-center gap-1 font-medium ${
                        s.bias === "long" ? "text-bull" : "text-bear"
                      }`}
                    >
                      <span className="text-xs">{s.bias === "long" ? "▲" : "▼"}</span>
                      {s.bias}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 font-mono text-xs text-muted">
                    {s.ml_confidence?.toFixed(2) ?? "—"}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono">
                    {s.levels.entry.price.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono">
                    {s.levels.stop.price.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono">
                    {t1 ? t1.price.toFixed(2) : "—"}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono">{t1?.rr?.toFixed(1) ?? "—"}</td>
                  <td className="max-w-md px-3 py-2.5 text-xs text-muted">{s.narrative_short}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {errorEntries.length > 0 && <ScannerErrors entries={errorEntries} />}
    </div>
  );
}

function SummaryBar({ data }: { data: ScanResponse }) {
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-1 rounded-card border border-border bg-surface px-4 py-3 text-sm">
      <span className="font-mono text-base font-semibold">{data.symbol}</span>
      <span className="text-muted">
        Timeframe <span className="font-mono text-fg">{data.timeframe}</span>
      </span>
      <span className="text-muted">
        Signals <span className="font-mono text-fg">{data.signal_count}</span>
      </span>
    </div>
  );
}

function ScannerErrors({ entries }: { entries: [string, string][] }) {
  return (
    <details className="rounded-card border border-border bg-surface p-3 text-xs text-muted">
      <summary className="cursor-pointer select-none font-medium text-fg">
        {entries.length} scanner{entries.length === 1 ? "" : "s"} skipped
      </summary>
      <ul className="mt-2 space-y-1">
        {entries.map(([id, message]) => (
          <li key={id} className="font-mono">
            {id}: {message}
          </li>
        ))}
      </ul>
    </details>
  );
}
