"use client";

import { useRouter } from "next/navigation";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { SymbolCombobox } from "@/components/symbols/SymbolCombobox";

export function TopBar() {
  const router = useRouter();

  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-surface px-4">
      <div className="flex items-center gap-3">
        <span className="text-lg font-semibold tracking-tight">SwingScan</span>
        <span className="rounded bg-bg px-1.5 py-0.5 font-mono text-xs text-muted">v0.1.0</span>
      </div>
      <div className="flex items-center gap-3">
        <div className="hidden sm:block">
          <SymbolCombobox
            placeholder="Search symbols…"
            className="w-64"
            onSelect={(item) => router.push(`/symbols/${encodeURIComponent(item.symbol)}`)}
          />
        </div>
        <ThemeToggle />
      </div>
    </header>
  );
}
