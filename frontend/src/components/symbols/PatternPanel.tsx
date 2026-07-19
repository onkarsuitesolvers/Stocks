import type { ChartPatternOut, HarmonicPatternOut } from "@/lib/api";

function BiasBadge({ bias }: { bias: string }) {
  const cls =
    bias === "bullish"
      ? "bg-bull/15 text-bull"
      : bias === "bearish"
        ? "bg-bear/15 text-bear"
        : "bg-muted/15 text-muted";
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium capitalize ${cls}`}>{bias}</span>
  );
}

export function ChartPatternList({ patterns }: { patterns: ChartPatternOut[] }) {
  if (patterns.length === 0) {
    return (
      <p className="text-sm text-muted">No chart patterns detected on this timeframe right now.</p>
    );
  }
  return (
    <ul className="space-y-3">
      {patterns.map((p, i) => (
        <li key={`${p.name}-${i}`} className="rounded-card border border-border bg-surface p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm font-medium capitalize">{p.name.replace(/_/g, " ")}</span>
            <BiasBadge bias={p.bias} />
          </div>
          <p className="mt-1 text-xs text-muted">{p.description}</p>
          {(p.neckline != null || p.target != null) && (
            <div className="mt-2 flex gap-4 font-mono text-xs text-muted">
              {p.neckline != null && <span>Neckline {p.neckline.toFixed(2)}</span>}
              {p.target != null && <span>Target {p.target.toFixed(2)}</span>}
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

export function HarmonicPatternList({ patterns }: { patterns: HarmonicPatternOut[] }) {
  if (patterns.length === 0) {
    return <p className="text-sm text-muted">No harmonic patterns detected right now.</p>;
  }
  return (
    <ul className="space-y-3">
      {patterns.map((p, i) => (
        <li key={`${p.name}-${i}`} className="rounded-card border border-border bg-surface p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm font-medium uppercase">{p.name}</span>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-accent/15 px-2 py-0.5 text-xs font-medium capitalize text-accent">
                {p.status}
              </span>
              <BiasBadge bias={p.bias} />
            </div>
          </div>
          <p className="mt-1 text-xs text-muted">{p.description}</p>
          <div className="mt-2 flex flex-wrap gap-3 font-mono text-xs text-muted">
            {Object.entries(p.ratios).map(([k, v]) => (
              <span key={k}>
                {k} {v.toFixed(3)}
              </span>
            ))}
          </div>
          <p className="mt-1 font-mono text-xs text-muted">
            PRZ {p.prz_low.toFixed(2)} – {p.prz_high.toFixed(2)}
          </p>
        </li>
      ))}
    </ul>
  );
}
