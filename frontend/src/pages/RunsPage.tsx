import { GitCompare } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import RunStatusBadge from "../components/RunStatusBadge";
import { useRuns } from "../lib/runs";

export default function RunsPage() {
  const runs = useRuns();
  const navigate = useNavigate();
  const [picked, setPicked] = useState<string[]>([]);

  if (runs.isPending) return <p className="text-slate-400">Loading…</p>;
  if (runs.isError) return <p className="text-rose-300">{runs.error.message}</p>;

  function toggle(id: string) {
    // Keep at most two: ticking a third drops the oldest pick.
    setPicked((current) =>
      current.includes(id) ? current.filter((p) => p !== id) : [...current, id].slice(-2),
    );
  }

  const [first, second] = picked.map((id) => runs.data?.find((r) => r.id === id));
  const sameData =
    first !== undefined &&
    second !== undefined &&
    first.dataset_version_id === second.dataset_version_id;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">Runs</h1>
        {runs.data.length > 1 && (
          <div className="flex items-center gap-3 text-sm">
            {picked.length === 2 && !sameData && (
              <span className="text-amber-300">Pick two runs on the same dataset version</span>
            )}
            {picked.length < 2 && (
              <span className="text-slate-500">Tick two runs to compare them</span>
            )}
            <button
              type="button"
              disabled={!sameData}
              onClick={() => navigate(`/compare?a=${picked[0]}&b=${picked[1]}`)}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-1.5 font-semibold hover:bg-indigo-500 disabled:opacity-40"
            >
              <GitCompare className="size-4" /> Compare
            </button>
          </div>
        )}
      </div>

      {runs.data.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-slate-800 p-10 text-center text-slate-400">
          No runs yet. Open a dataset and press "Start run".
        </p>
      ) : (
        <ul className="divide-y divide-slate-800 rounded-2xl border border-slate-800">
          {runs.data.map((run) => (
            <li key={run.id} className="flex items-center hover:bg-slate-900">
              <input
                type="checkbox"
                aria-label={`Compare ${run.name}`}
                checked={picked.includes(run.id)}
                onChange={() => toggle(run.id)}
                className="ml-5 size-4 accent-indigo-500"
              />
              <Link
                to={`/runs/${run.id}`}
                className="flex flex-1 items-center justify-between gap-4 px-5 py-4"
              >
                <div>
                  <p className="font-medium">{run.name}</p>
                  <p className="text-sm text-slate-400">
                    {run.model} · {new Date(run.created_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-4 text-sm text-slate-400">
                  {run.completed_count > 0 && (
                    <span className="font-medium text-slate-200">
                      {Math.round((run.passed_count / run.completed_count) * 100)}% passed
                    </span>
                  )}
                  <span>
                    {run.completed_count + run.failed_count}/{run.item_count}
                  </span>
                  <RunStatusBadge status={run.status} />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
