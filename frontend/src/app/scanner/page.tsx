"use client";

import { Fragment, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api, type PatternDef, type PatternMatch } from "@/lib/api";
import { ScoreBadge } from "@/components/scanner/ScoreBadge";
import { FavouriteStar } from "@/components/scanner/FavouriteStar";
import { PatternBacktestPanel } from "@/components/scanner/PatternBacktestPanel";
import { SectorRotationPanel } from "@/components/scanner/SectorRotationPanel";
import { useFavourites } from "@/lib/useFavourites";

type ScanState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; matchCount: number; matches: PatternMatch[]; errorCount: number }
  | { kind: "error"; message: string };

const BIAS_DOT: Record<string, string> = {
  bullish: "bg-bull",
  bearish: "bg-bear",
  neutral: "bg-muted",
};

export default function ScannerPage() {
  const [patterns, setPatterns] = useState<PatternDef[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [provider, setProvider] = useState<"yahoo" | "synthetic">("yahoo");
  const [minProbability, setMinProbability] = useState(60);
  const [favouritesOnly, setFavouritesOnly] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [scanState, setScanState] = useState<ScanState>({ kind: "idle" });
  const { favourites, isFavourite, toggle } = useFavourites();

  useEffect(() => {
    api
      .patterns()
      .then(setPatterns)
      .catch(() => setPatterns([]));
  }, []);

  const selected = useMemo(
    () => patterns.find((p) => p.id === selectedId) ?? null,
    [patterns, selectedId],
  );
  const chartPatterns = patterns.filter((p) => p.kind === "chart");
  const candlePatterns = patterns.filter((p) => p.kind === "candlestick");

  async function runScan(patternId: string, minProb = minProbability, prov = provider) {
    setSelectedId(patternId);
    setExpanded(null);
    setScanState({ kind: "loading" });
    try {
      const data = await api.patternScan({
        pattern_id: patternId,
        provider: prov,
        min_probability: minProb,
        limit: 30,
      });
      setScanState({
        kind: "done",
        matchCount: data.match_count,
        matches: data.matches,
        errorCount: Object.keys(data.errors).length,
      });
    } catch (err) {
      setScanState({ kind: "error", message: err instanceof Error ? err.message : "Scan failed" });
    }
  }

  const visibleMatches =
    scanState.kind === "done"
      ? favouritesOnly
        ? scanState.matches.filter((m) => isFavourite(m.symbol, m.pattern_id))
        : scanState.matches
      : [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Scanner</h1>
        <p className="mt-1 text-sm text-muted">
          Pick a chart pattern to sweep the universe for stocks currently forming it with high
          probability — favourite the ones you like, then backtest before you trade.
        </p>
      </div>

      <section className="space-y-3 rounded-card border border-border bg-surface p-4">
        <div>
          <p className="mb-2 text-xs uppercase tracking-wide text-muted">
            Chart patterns (forming only)
          </p>
          <div className="flex flex-wrap gap-2">
            {chartPatterns.map((p) => (
              <PatternChip
                key={p.id}
                pattern={p}
                active={p.id === selectedId}
                onClick={() => runScan(p.id)}
              />
            ))}
          </div>
        </div>
        <div>
          <p className="mb-2 text-xs uppercase tracking-wide text-muted">Candlestick patterns</p>
          <div className="flex flex-wrap gap-2">
            {candlePatterns.map((p) => (
              <PatternChip
                key={p.id}
                pattern={p}
                active={p.id === selectedId}
                onClick={() => runScan(p.id)}
              />
            ))}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4 border-t border-border pt-3 text-xs text-muted">
          <label className="flex items-center gap-2">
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
                if (selectedId) runScan(selectedId, next);
              }}
            />
            <span className="font-mono text-fg">{minProbability}</span>
          </label>
          <label className="flex items-center gap-2">
            Data
            <select
              value={provider}
              onChange={(e) => {
                const next = e.target.value as "yahoo" | "synthetic";
                setProvider(next);
                if (selectedId) runScan(selectedId, minProbability, next);
              }}
              className="rounded-md border border-border bg-bg px-2 py-1 text-sm text-fg outline-none focus:border-accent"
            >
              <option value="yahoo">Live (Yahoo)</option>
              <option value="synthetic">Demo (offline)</option>
            </select>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={favouritesOnly}
              onChange={(e) => setFavouritesOnly(e.target.checked)}
            />
            Favourites only
          </label>
        </div>
      </section>

      {scanState.kind === "idle" && (
        <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
          Click a pattern above to scan the universe for stocks matching it right now.
        </div>
      )}
      {scanState.kind === "loading" && (
        <p className="text-sm text-muted">Scanning the universe for {selected?.label}…</p>
      )}
      {scanState.kind === "error" && (
        <div className="rounded-card border border-bear/40 bg-bear/10 p-4 text-sm text-bear">
          {scanState.message}
        </div>
      )}
      {scanState.kind === "done" && selected && (
        <ResultsTable
          pattern={selected}
          matches={visibleMatches}
          provider={provider}
          expanded={expanded}
          onExpand={setExpanded}
          isFavourite={isFavourite}
          onToggleFavourite={toggle}
          errorCount={scanState.errorCount}
        />
      )}

      {favourites.length > 0 && (
        <section className="space-y-2 rounded-card border border-border bg-surface p-4">
          <h2 className="text-sm font-semibold">Your favourites</h2>
          <ul className="divide-y divide-border">
            {favourites.map((f) => (
              <li key={f.key} className="flex items-center justify-between gap-3 py-2 text-sm">
                <div className="flex items-center gap-2">
                  <FavouriteStar
                    active
                    label={`Remove ${f.symbol} · ${f.pattern_label} from favourites`}
                    onToggle={() => toggle(f.symbol, f.pattern_id, f.name, f.pattern_label)}
                  />
                  <Link
                    href={`/symbols/${encodeURIComponent(f.symbol)}`}
                    className="font-mono hover:text-accent"
                  >
                    {f.symbol}
                  </Link>
                  <span className="text-muted">{f.name}</span>
                </div>
                <span className="text-xs text-muted">{f.pattern_label}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <SectorRotationPanel provider={provider} />
    </div>
  );
}

function PatternChip({
  pattern,
  active,
  onClick,
}: {
  pattern: PatternDef;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={pattern.description}
      className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors ${
        active
          ? "border-accent bg-accent/15 text-accent"
          : "border-border bg-bg text-fg hover:border-accent/50"
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${BIAS_DOT[pattern.bias] ?? "bg-muted"}`}
        aria-hidden
      />
      {pattern.label}
    </button>
  );
}

function ResultsTable({
  pattern,
  matches,
  provider,
  expanded,
  onExpand,
  isFavourite,
  onToggleFavourite,
  errorCount,
}: {
  pattern: PatternDef;
  matches: PatternMatch[];
  provider: string;
  expanded: string | null;
  onExpand: (symbol: string | null) => void;
  isFavourite: (symbol: string, patternId: string) => boolean;
  onToggleFavourite: (
    symbol: string,
    patternId: string,
    name: string,
    patternLabel: string,
  ) => void;
  errorCount: number;
}) {
  if (matches.length === 0) {
    return (
      <div className="rounded-card border border-border bg-surface p-6 text-sm text-muted">
        No high-probability {pattern.label} setups right now. Try lowering the min probability or
        switching data source.
        {errorCount > 0 && ` (${errorCount} symbols failed to fetch and were skipped.)`}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-card border border-border">
      <table className="w-full text-sm">
        <thead className="bg-surface text-left text-xs uppercase text-muted">
          <tr>
            <th className="px-3 py-2" />
            <th className="px-3 py-2">Symbol</th>
            <th className="px-3 py-2">Sector</th>
            <th className="px-3 py-2">Bias</th>
            <th className="px-3 py-2">Probability</th>
            <th className="px-3 py-2 text-right">Last</th>
            <th className="px-3 py-2 text-right">Neckline / Target</th>
            <th className="px-3 py-2" />
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {matches.map((m) => (
            <Fragment key={m.symbol}>
              <tr className="hover:bg-surface/60">
                <td className="px-3 py-2">
                  <FavouriteStar
                    active={isFavourite(m.symbol, m.pattern_id)}
                    label={`Favourite ${m.symbol} · ${pattern.label}`}
                    onToggle={() =>
                      onToggleFavourite(m.symbol, m.pattern_id, m.name, pattern.label)
                    }
                  />
                </td>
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
                <td className="px-3 py-2">
                  <span
                    className={
                      m.bias === "bearish"
                        ? "text-bear"
                        : m.bias === "bullish"
                          ? "text-bull"
                          : "text-muted"
                    }
                  >
                    {m.bias}
                  </span>
                </td>
                <td className="px-3 py-2">
                  <ScoreBadge score={m.probability} />
                </td>
                <td className="px-3 py-2 text-right font-mono">{m.last_price.toFixed(2)}</td>
                <td className="px-3 py-2 text-right font-mono text-xs">
                  {m.neckline != null ? m.neckline.toFixed(2) : "—"}
                  {m.target != null ? ` / ${m.target.toFixed(2)}` : ""}
                </td>
                <td className="px-3 py-2 text-right">
                  {pattern.backtestable && (
                    <button
                      type="button"
                      onClick={() => onExpand(expanded === m.symbol ? null : m.symbol)}
                      className="rounded-md border border-border px-2 py-1 text-xs text-fg hover:border-accent hover:text-accent"
                    >
                      {expanded === m.symbol ? "Hide backtest" : "Backtest"}
                    </button>
                  )}
                </td>
              </tr>
              {expanded === m.symbol && pattern.backtestable && (
                <tr>
                  <td colSpan={8} className="bg-bg/50 p-0">
                    <PatternBacktestPanel
                      symbol={m.symbol}
                      patternDef={pattern}
                      provider={provider}
                    />
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
}
