import Link from "next/link";
import { BackendStatus } from "@/components/BackendStatus";

const SHORTCUTS: { title: string; body: string; href: string }[] = [
  {
    title: "Scanner",
    body: "Browse chart patterns, filter high-probability setups across the universe, and check sector rotation.",
    href: "/scanner",
  },
  {
    title: "Symbols",
    body: "Live trend, trendlines, support/resistance, and chart & harmonic patterns for any stock.",
    href: "/symbols",
  },
  {
    title: "Backtests",
    body: "Backtest the full scanner fleet — or a single pattern — over a stock's history.",
    href: "/backtests",
  },
];

export default function DashboardPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-muted">
          AI Swing Trading Scanner — find high-probability chart patterns worth trading, favourite
          them, and backtest before you risk anything.
        </p>
      </div>

      <BackendStatus />

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {SHORTCUTS.map((card) => (
          <Link
            key={card.title}
            href={card.href}
            className="rounded-card border border-border bg-surface p-4 transition-colors hover:bg-bg"
          >
            <h2 className="text-sm font-medium">{card.title}</h2>
            <p className="mt-2 text-xs text-muted">{card.body}</p>
          </Link>
        ))}
      </section>
    </div>
  );
}
