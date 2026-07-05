import Link from "next/link";

const NAV_ITEMS: { label: string; href: string }[] = [
  { label: "Dashboard", href: "/" },
  { label: "Scanner", href: "/scanner" },
  { label: "Symbols", href: "/symbols" },
  { label: "Watchlist", href: "/watchlist" },
  { label: "Portfolio", href: "/portfolio" },
  { label: "Backtests", href: "/backtests" },
  { label: "Alerts", href: "/alerts" },
  { label: "Journal", href: "/journal" },
  { label: "Settings", href: "/settings" },
];

export function Sidebar() {
  return (
    <aside className="hidden w-56 shrink-0 border-r border-border bg-surface md:block">
      <nav className="flex flex-col gap-1 p-3">
        {NAV_ITEMS.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-bg hover:text-fg"
          >
            {item.label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}
