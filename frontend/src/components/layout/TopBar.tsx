import { ThemeToggle } from "@/components/layout/ThemeToggle";

export function TopBar() {
  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-surface px-4">
      <div className="flex items-center gap-3">
        <span className="text-lg font-semibold tracking-tight">SwingScan</span>
        <span className="rounded bg-bg px-1.5 py-0.5 font-mono text-xs text-muted">v0.1.0</span>
      </div>
      <div className="flex items-center gap-3">
        <input
          type="search"
          placeholder="Search symbols…  (⌘K)"
          aria-label="Search symbols"
          className="hidden w-64 rounded-md border border-border bg-bg px-3 py-1.5 text-sm outline-none focus:border-accent sm:block"
        />
        <ThemeToggle />
      </div>
    </header>
  );
}
