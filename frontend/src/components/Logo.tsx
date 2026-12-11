/** Three stages wired in a row; the last one (the verdict) lights up. */
export default function Logo({ withName = true }: { withName?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <svg viewBox="0 0 28 16" className="h-4 w-7" aria-hidden>
        <path d="M3 8 H25" stroke="currentColor" strokeOpacity="0.35" strokeWidth="1.5" />
        <rect x="0.5" y="5" width="6" height="6" className="fill-dim" />
        <rect x="11" y="5" width="6" height="6" className="fill-dim" />
        <rect x="21.5" y="5" width="6" height="6" className="fill-accent" />
      </svg>
      {withName && (
        <span className="num text-sm font-semibold tracking-tight text-fg">
          eval<span className="text-accent">forge</span>
        </span>
      )}
    </span>
  );
}
