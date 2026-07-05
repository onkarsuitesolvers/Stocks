"use client";

import { useEffect, useState } from "react";
import { applyTheme, resolveInitialTheme, toggleTheme, type Theme } from "@/lib/theme";

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>("dark");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setTheme(resolveInitialTheme());
    setMounted(true);
  }, []);

  function onToggle() {
    const next = toggleTheme(theme);
    setTheme(next);
    applyTheme(next);
  }

  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
      className="rounded-md border border-border px-2.5 py-1.5 text-sm text-fg transition-colors hover:bg-surface"
    >
      {/* Render a stable label until mounted to avoid hydration mismatch. */}
      {mounted ? (theme === "dark" ? "☀️ Light" : "\u{1F319} Dark") : "○"}
    </button>
  );
}
