import { BackendStatus } from "@/components/BackendStatus";

const PHASE0_CARDS: { title: string; body: string }[] = [
  {
    title: "Market Overview",
    body: "Breadth, regime, and sector heat land in Phase 5 once the daily scan populates aggregates.",
  },
  {
    title: "Top Breakouts",
    body: "Ranked breakout signals appear here after the scanner fleet (Phase 6) is wired up.",
  },
  {
    title: "Reversal Candidates",
    body: "Double bottoms, CHOCH, and first-higher-low setups will stream in via WebSocket.",
  },
];

export default function DashboardPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-muted">
          AI Swing Trading Scanner — Phase 0 foundation. The scanner, charts, and live signals
          arrive in later phases per the roadmap.
        </p>
      </div>

      <BackendStatus />

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {PHASE0_CARDS.map((card) => (
          <article key={card.title} className="rounded-card border border-border bg-surface p-4">
            <h2 className="text-sm font-medium">{card.title}</h2>
            <p className="mt-2 text-xs text-muted">{card.body}</p>
          </article>
        ))}
      </section>
    </div>
  );
}
