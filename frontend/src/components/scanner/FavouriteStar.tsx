export function FavouriteStar({
  active,
  onToggle,
  label,
}: {
  active: boolean;
  onToggle: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onToggle();
      }}
      aria-label={label}
      aria-pressed={active}
      title={active ? "Remove from favourites" : "Add to favourites"}
      className={`text-lg leading-none transition-colors ${
        active ? "text-amber-400" : "text-muted hover:text-amber-400"
      }`}
    >
      {active ? "★" : "☆"}
    </button>
  );
}
