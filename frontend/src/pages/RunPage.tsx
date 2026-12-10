import { Check, RotateCcw, X } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";

import RunStatusBadge from "../components/RunStatusBadge";
import StartRunForm from "../components/StartRunForm";
import { isActive, SCORER_LABEL, useRun, useRunResults } from "../lib/runs";

function preview(value: unknown): string {
  if (value === null || value === undefined) return "—";
  return typeof value === "string" ? value : JSON.stringify(value);
}

export default function RunPage() {
  const { runId = "" } = useParams();
  const run = useRun(runId);
  const results = useRunResults(run.data);
  const [again, setAgain] = useState(false);

  if (run.isPending) return <p className="text-slate-400">Loading…</p>;
  if (run.isError) return <p className="text-rose-300">{run.error.message}</p>;

  const r = run.data;
  const done = r.completed_count + r.failed_count;
  const percent =
    r.item_count > 0 ? Math.round((done / r.item_count) * 100) : 100;
  const scored =
    results.data?.filter((result) => result.passed !== null).length ?? 0;
  const score = scored > 0 ? Math.round((r.passed_count / scored) * 100) : null;

  return (
    <div className="space-y-6">
      <div>
        <Link to="/runs" className="text-sm text-indigo-400 hover:underline">
          ← All runs
        </Link>
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold">{r.name}</h1>
          <RunStatusBadge status={r.status} />
          {!isActive(r) && !again && (
            <button
              type="button"
              onClick={() => setAgain(true)}
              className="ml-auto inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800"
            >
              <RotateCcw className="size-4" /> Run again
            </button>
          )}
        </div>
        <p className="mt-1 text-sm text-slate-400">
          {r.provider} · {r.model} · max {r.params.max_tokens ?? "?"} tokens
          {r.params.temperature != null &&
            ` · temperature ${r.params.temperature}`}
        </p>
      </div>

      {again && (
        <StartRunForm
          key={r.id}
          datasetId={r.dataset_id}
          version={r.version}
          variables={[]}
          initial={r}
          onCancel={() => setAgain(false)}
        />
      )}

      {score !== null && (
        <div className="flex items-baseline gap-3 rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <span className="text-4xl font-bold">{score}%</span>
          <span className="text-slate-400">
            {r.passed_count} of {scored} passed · {SCORER_LABEL[r.scorer]}
          </span>
        </div>
      )}

      <div className="space-y-2">
        <div className="flex justify-between text-sm text-slate-400">
          <span>
            {done} of {r.item_count} done · {r.completed_count} answered ·{" "}
            {r.failed_count} failed
          </span>
          <span>{percent}%</span>
        </div>
        <div className="h-2 overflow-hidden rounded-full bg-slate-800">
          <div
            className="h-full bg-indigo-500 transition-all"
            style={{ width: `${percent}%` }}
          />
        </div>
      </div>

      {r.error && (
        <p
          role="alert"
          className="rounded-lg bg-rose-950 px-3 py-2 text-sm text-rose-300"
        >
          {r.error}
        </p>
      )}

      <details className="rounded-2xl border border-slate-800 bg-slate-900 p-4 text-sm">
        <summary className="cursor-pointer text-slate-400">
          Prompt template
        </summary>
        <pre className="mt-3 whitespace-pre-wrap font-mono text-xs">
          {r.prompt_template}
        </pre>
      </details>

      {results.data && (
        <div className="overflow-x-auto rounded-2xl border border-slate-800">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">#</th>
                <th className="px-4 py-3 font-medium">Input</th>
                <th className="px-4 py-3 font-medium">Expected</th>
                <th className="px-4 py-3 font-medium">Output</th>
                <th className="px-4 py-3 font-medium">Pass</th>
                <th className="px-4 py-3 font-medium">Latency</th>
                <th className="px-4 py-3 font-medium">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {results.data.map((result) => (
                <tr key={result.position} className="align-top">
                  <td className="px-4 py-3 text-slate-500">
                    {result.position + 1}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">
                    {preview(result.input)}
                  </td>
                  <td className="px-4 py-3">{preview(result.expected)}</td>
                  <td className="max-w-md px-4 py-3 whitespace-pre-wrap">
                    {result.status === "pending" && (
                      <span className="text-slate-500">…</span>
                    )}
                    {result.status === "failed" && (
                      <span className="text-rose-300">{result.error}</span>
                    )}
                    {result.status === "succeeded" && result.output}
                  </td>
                  <td className="px-4 py-3">
                    {result.passed === true && (
                      <Check
                        aria-label="passed"
                        className="size-5 text-emerald-400"
                      />
                    )}
                    {result.passed === false && (
                      <X aria-label="failed" className="size-5 text-rose-400" />
                    )}
                    {result.passed === null && (
                      <span className="text-slate-500">—</span>
                    )}
                    {result.judge_reason && (
                      <p className="mt-1 max-w-xs text-xs text-slate-400">
                        {result.judge_reason}
                      </p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-400">
                    {result.latency_ms != null
                      ? `${result.latency_ms} ms`
                      : "—"}
                  </td>
                  <td className="px-4 py-3 text-slate-400">
                    {result.input_tokens != null
                      ? `${result.input_tokens} → ${result.output_tokens ?? 0}`
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
