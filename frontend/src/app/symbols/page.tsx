"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const QUICK_LINKS = ["AAPL", "MSFT", "NVDA", "TSLA", "RELIANCE.NS", "TCS.NS", "INFY.NS"];

export default function SymbolsPage() {
  const router = useRouter();
  const [ticker, setTicker] = useState("AAPL");

  function go(value: string) {
    const trimmed = value.trim().toUpperCase();
    if (trimmed) router.push(`/symbols/${encodeURIComponent(trimmed)}`);
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Symbols</h1>
        <p className="mt-1 text-sm text-muted">
          Look up a ticker for live daily-timeframe trend, trendlines, support/resistance, chart
          patterns, and harmonic patterns — pulled from Yahoo Finance, no mock data.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          go(ticker);
        }}
        className="flex gap-2"
      >
        <input
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="e.g. AAPL or RELIANCE.NS"
          className="w-64 rounded-md border border-border bg-bg px-3 py-2 text-sm text-fg outline-none focus:border-accent"
        />
        <button
          type="submit"
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90"
        >
          Analyze
        </button>
      </form>

      <div>
        <p className="mb-2 text-xs uppercase tracking-wide text-muted">Quick links</p>
        <div className="flex flex-wrap gap-2">
          {QUICK_LINKS.map((t) => (
            <button
              key={t}
              onClick={() => go(t)}
              className="rounded-md border border-border bg-surface px-3 py-1.5 text-sm text-fg hover:bg-bg"
            >
              {t}
            </button>
          ))}
        </div>
        <p className="mt-3 text-xs text-muted">
          NSE/BSE symbols need the exchange suffix Yahoo expects (e.g. <code>RELIANCE.NS</code>).
        </p>
      </div>
    </div>
  );
}
