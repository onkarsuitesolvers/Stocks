export function EquitySparkline({ points }: { points: number[] }) {
  if (points.length < 2) return null;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const span = max - min || 1;
  const w = 600;
  const h = 120;
  const path = points
    .map((p, i) => {
      const x = (i / (points.length - 1)) * w;
      const y = h - ((p - min) / span) * h;
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const up = points[points.length - 1]! >= points[0]!;
  return (
    <div className="rounded-card border border-border bg-surface p-3">
      <div className="mb-2 text-xs text-muted">Equity curve</div>
      <svg viewBox={`0 0 ${w} ${h}`} className="h-32 w-full" preserveAspectRatio="none">
        <path
          d={path}
          fill="none"
          stroke={up ? "rgb(var(--bull))" : "rgb(var(--bear))"}
          strokeWidth={2}
        />
      </svg>
    </div>
  );
}
