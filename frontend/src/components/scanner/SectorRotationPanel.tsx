"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, type SectorRotationResponse } from "@/lib/api";

type State =
  | { kind: "loading" }
  | { kind: "done"; data: SectorRotationResponse }
  | { kind: "error"; message: string };

export function SectorRotationPanel({ provider }: { provider: string }) {
  const [weeks, setWeeks] = useState(2);
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    setState({ kind: "loading" });
    api
      .sectorRotation({ provider, weeks })
      .then((data) => {
        if (!cancelled) setState({ kind: "done", data });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setState({
            kind: "error",
            message: err instanceof Error ? err.message : "Failed to load sector rotation",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [provider, weeks]);

  return (
    <section className="space-y-3 rounded-card border border-border bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold">Sector rotation</h2>
          <p className="text-xs text-muted">
            Sectors — and the stocks within them — with the strongest trailing momentum, a proxy for
            likely outperformance over the next {weeks === 1 ? "week" : `${weeks} weeks`}. Not a
            forecast: money already rotating in tends to keep rotating in a little longer.
          </p>
        </div>
        <label className="flex shrink-0 items-center gap-2 text-xs text-muted">
          Window
          <select
            value={weeks}
            onChange={(e) => setWeeks(Number(e.target.value))}
            className="rounded-md border border-border bg-bg px-2 py-1 text-sm text-fg outline-none focus:border-accent"
          >
            <option value={1}>1 week</option>
            <option value={2}>2 weeks</option>
            <option value={3}>3 weeks</option>
            <option value={4}>4 weeks</option>
          </select>
        </label>
      </div>

      {state.kind === "loading" && <p className="text-sm text-muted">Ranking sectors…</p>}
      {state.kind === "error" && <p className="text-sm text-bear">{state.message}</p>}
      {state.kind === "done" && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {state.data.rankings.map((r, i) => (
            <div key={r.sector} className="rounded-card border border-border bg-bg p-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-medium">
                  #{i + 1} {r.sector}
                </span>
                <span
                  className={`font-mono text-sm ${r.avg_momentum_pct >= 0 ? "text-bull" : "text-bear"}`}
                >
                  {r.avg_momentum_pct >= 0 ? "+" : ""}
                  {r.avg_momentum_pct.toFixed(1)}%
                </span>
              </div>
              <ul className="mt-2 space-y-1.5">
                {r.top_stocks.map((s) => (
                  <li key={s.symbol} className="flex items-center justify-between gap-2 text-xs">
                    <Link
                      href={`/symbols/${encodeURIComponent(s.symbol)}`}
                      className="font-mono text-fg hover:text-accent"
                    >
                      {s.symbol}
                    </Link>
                    <span className="truncate text-muted">{s.name}</span>
                    <span
                      className={`shrink-0 font-mono ${s.momentum_pct >= 0 ? "text-bull" : "text-bear"}`}
                    >
                      {s.momentum_pct >= 0 ? "+" : ""}
                      {s.momentum_pct.toFixed(1)}%
                    </span>
                  </li>
                ))}
                {r.top_stocks.length === 0 && (
                  <li className="text-xs text-muted">No stocks above their 20-EMA yet</li>
                )}
              </ul>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
