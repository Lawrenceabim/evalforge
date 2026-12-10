import type { RunStatus } from "../lib/runs";

const STYLES: Record<RunStatus, string> = {
  queued: "bg-slate-800 text-slate-300",
  running: "bg-indigo-950 text-indigo-300",
  succeeded: "bg-emerald-950 text-emerald-300",
  failed: "bg-rose-950 text-rose-300",
  cancelled: "bg-slate-800 text-slate-400",
};

export default function RunStatusBadge({ status }: { status: RunStatus }) {
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${STYLES[status]}`}>
      {status}
    </span>
  );
}
