const TIERS: { min: number; label: string; className: string }[] = [
  { min: 90, label: "elite", className: "bg-bull/20 text-bull border-bull/40" },
  { min: 80, label: "strong", className: "bg-bull/15 text-bull border-bull/30" },
  { min: 70, label: "good", className: "bg-accent/15 text-accent border-accent/30" },
  { min: 60, label: "okay", className: "bg-muted/15 text-fg border-border" },
  { min: 50, label: "weak", className: "bg-bear/10 text-muted border-border" },
  { min: 0, label: "fail", className: "bg-bear/15 text-bear border-bear/30" },
];

export function ScoreBadge({ score }: { score: number }) {
  const tier = TIERS.find((t) => score >= t.min) ?? TIERS[TIERS.length - 1]!;
  return (
    <span
      className={`inline-flex min-w-[3rem] items-center justify-center rounded-md border px-2 py-0.5 font-mono text-sm ${tier.className}`}
      title={tier.label}
    >
      {score}
    </span>
  );
}
