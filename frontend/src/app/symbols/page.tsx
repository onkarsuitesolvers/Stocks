"use client";

import { useRouter } from "next/navigation";
import { SymbolCombobox } from "@/components/symbols/SymbolCombobox";

export default function SymbolsPage() {
  const router = useRouter();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Symbols</h1>
        <p className="mt-1 text-sm text-muted">
          Look up a stock for live daily-timeframe trend, trendlines, support/resistance, chart
          patterns, and harmonic patterns — pulled from Yahoo Finance, no mock data.
        </p>
      </div>

      <div>
        <p className="mb-2 text-xs uppercase tracking-wide text-muted">Search by name or symbol</p>
        <SymbolCombobox
          className="w-full max-w-md"
          autoFocus
          onSelect={(item) => router.push(`/symbols/${encodeURIComponent(item.symbol)}`)}
        />
      </div>
    </div>
  );
}
