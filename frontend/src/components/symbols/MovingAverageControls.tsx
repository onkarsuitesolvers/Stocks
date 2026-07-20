const MA_PERIODS = [5, 9, 20, 50, 100, 200] as const;

export function MovingAverageControls({
  selected,
  onChange,
}: {
  selected: number[];
  onChange: (next: number[]) => void;
}) {
  function toggle(period: number) {
    const next = selected.includes(period)
      ? selected.filter((p) => p !== period)
      : [...selected, period].sort((a, b) => a - b);
    onChange(next);
  }

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <span className="text-muted">Moving averages</span>
      {MA_PERIODS.map((p) => {
        const active = selected.includes(p);
        return (
          <label
            key={p}
            className={`cursor-pointer rounded-md border px-2 py-1 font-mono transition-colors ${
              active
                ? "border-accent bg-accent/10 text-accent"
                : "border-border text-muted hover:text-fg"
            }`}
          >
            <input
              type="checkbox"
              checked={active}
              onChange={() => toggle(p)}
              className="sr-only"
              aria-label={`Toggle EMA ${p}`}
            />
            EMA {p}
          </label>
        );
      })}
    </div>
  );
}
