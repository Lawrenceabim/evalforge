import { Link } from "react-router";

import RunStatusBadge from "../components/RunStatusBadge";
import { useRuns } from "../lib/runs";

export default function RunsPage() {
  const runs = useRuns();

  if (runs.isPending) return <p className="text-slate-400">Loading…</p>;
  if (runs.isError) return <p className="text-rose-300">{runs.error.message}</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Runs</h1>

      {runs.data.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-slate-800 p-10 text-center text-slate-400">
          No runs yet. Open a dataset and press "Start run".
        </p>
      ) : (
        <ul className="divide-y divide-slate-800 rounded-2xl border border-slate-800">
          {runs.data.map((run) => (
            <li key={run.id}>
              <Link
                to={`/runs/${run.id}`}
                className="flex items-center justify-between gap-4 px-5 py-4 hover:bg-slate-900"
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
