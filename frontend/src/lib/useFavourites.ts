"use client";

import { useCallback, useEffect, useState } from "react";

/**
 * Favourite pattern matches, kept client-side (localStorage) since the
 * backend has no user accounts — there is nothing to persist favourites
 * against server-side.
 */
export interface FavouriteEntry {
  key: string; // `${symbol}::${pattern_id}`
  symbol: string;
  name: string;
  pattern_id: string;
  pattern_label: string;
  added_at: string;
}

const STORAGE_KEY = "swingscan.favourites.v1";

function makeKey(symbol: string, patternId: string): string {
  return `${symbol}::${patternId}`;
}

function readStore(): FavouriteEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as FavouriteEntry[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeStore(entries: FavouriteEntry[]): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  window.dispatchEvent(new StorageEvent("storage", { key: STORAGE_KEY }));
}

export function useFavourites() {
  const [entries, setEntries] = useState<FavouriteEntry[]>([]);

  useEffect(() => {
    setEntries(readStore());
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY || e.key === null) setEntries(readStore());
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const isFavourite = useCallback(
    (symbol: string, patternId: string) =>
      entries.some((e) => e.key === makeKey(symbol, patternId)),
    [entries],
  );

  const toggle = useCallback(
    (symbol: string, patternId: string, name: string, patternLabel: string) => {
      const key = makeKey(symbol, patternId);
      const current = readStore();
      const exists = current.some((e) => e.key === key);
      const next = exists
        ? current.filter((e) => e.key !== key)
        : [
            ...current,
            {
              key,
              symbol,
              name,
              pattern_id: patternId,
              pattern_label: patternLabel,
              added_at: new Date().toISOString(),
            },
          ];
      writeStore(next);
      setEntries(next);
    },
    [],
  );

  return { favourites: entries, isFavourite, toggle };
}
