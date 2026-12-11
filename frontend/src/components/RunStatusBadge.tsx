import type { RunStatus } from "../lib/runs";

const STYLES: Record<RunStatus, { dot: string; text: string }> = {
  queued: { dot: "bg-mute", text: "text-dim" },
  running: { dot: "bg-accent animate-pulse", text: "text-accent" },
  succeeded: { dot: "bg-pass", text: "text-pass" },
  failed: { dot: "bg-fail", text: "text-fail" },
  cancelled: { dot: "bg-mute", text: "text-mute" },
};

export default function RunStatusBadge({ status }: { status: RunStatus }) {
  const style = STYLES[status];
  return (
    <span
      className={`num inline-flex items-center gap-1.5 rounded border border-line bg-base px-2 py-0.5 text-[11px] tracking-wide uppercase ${style.text}`}
    >
      <span className={`size-1.5 rounded-full ${style.dot}`} />
      {status}
    </span>
  );
}
