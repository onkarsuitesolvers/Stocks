"use client";

import { useEffect, useRef, useState } from "react";
import { api, type UniverseSymbolOut } from "@/lib/api";

/**
 * Searchable stock picker — filters the curated universe by symbol or company
 * name as you type. Replaces free-text ticker entry so a trader never has to
 * remember/type an exact symbol.
 */
export function SymbolCombobox({
  onSelect,
  placeholder = "Search stocks by name or symbol…",
  autoFocus = false,
  className = "w-72",
}: {
  onSelect: (symbol: UniverseSymbolOut) => void;
  placeholder?: string;
  autoFocus?: boolean;
  className?: string;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<UniverseSymbolOut[]>([]);
  const [open, setOpen] = useState(false);
  const [highlighted, setHighlighted] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    const handle = setTimeout(() => {
      api
        .symbolsUniverse(query, 20)
        .then((res) => {
          if (!cancelled) setResults(res);
        })
        .catch(() => {
          if (!cancelled) setResults([]);
        });
    }, 120);
    return () => {
      cancelled = true;
      clearTimeout(handle);
    };
  }, [query]);

  useEffect(() => {
    function onClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  function select(item: UniverseSymbolOut) {
    onSelect(item);
    setQuery("");
    setOpen(false);
  }

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <input
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
          setHighlighted(0);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={(e) => {
          if (!open) return;
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setHighlighted((h) => Math.min(h + 1, results.length - 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setHighlighted((h) => Math.max(h - 1, 0));
          } else if (e.key === "Enter") {
            e.preventDefault();
            const item = results[highlighted];
            if (item) select(item);
          } else if (e.key === "Escape") {
            setOpen(false);
          }
        }}
        placeholder={placeholder}
        autoFocus={autoFocus}
        aria-label="Search stocks"
        className="w-full rounded-md border border-border bg-bg px-3 py-1.5 text-sm text-fg outline-none focus:border-accent"
      />
      {open && results.length > 0 && (
        <ul className="absolute z-20 mt-1 max-h-72 w-full min-w-[18rem] overflow-y-auto rounded-md border border-border bg-surface shadow-lg">
          {results.map((item, i) => (
            <li key={item.symbol}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => select(item)}
                className={`flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-sm hover:bg-bg ${
                  i === highlighted ? "bg-bg" : ""
                }`}
              >
                <span className="truncate">
                  <span className="font-mono font-medium">{item.symbol}</span>
                  <span className="ml-2 text-muted">{item.name}</span>
                </span>
                <span className="shrink-0 text-xs text-muted">{item.sector}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
