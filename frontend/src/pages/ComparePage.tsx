import { Check, X } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import {
  SCORER_LABEL,
  useRun,
  useRunResults,
  type Run,
  type RunResult,
} from "../lib/runs";

function preview(value: unknown): string {
  if (value === null || value === undefined) return "—";
  return typeof value === "string" ? value : JSON.stringify(value);
}

function scoreOf(results: RunResult[]): { passed: number; scored: number } {
  const scored = results.filter((r) => r.passed !== null);
  return { passed: scored.filter((r) => r.passed).length, scored: scored.length };
}

function RunCard({ label, run, results }: { label: string; run: Run; results: RunResult[] }) {
  const { passed, scored } = scoreOf(results);
  return (
    <Link
      to={`/runs/${run.id}`}
      className="block rounded-2xl border border-slate-800 bg-slate-900 p-5 hover:border-slate-700"
    >
      <p className="text-xs font-semibold tracking-wide text-indigo-400">{label}</p>
      <p className="mt-1 font-medium">{run.name}</p>
      <p className="text-sm text-slate-400">
        {run.model} · {SCORER_LABEL[run.scorer]}
      </p>
      <p className="mt-3 text-3xl font-bold">
        {scored > 0 ? `${Math.round((passed / scored) * 100)}%` : "—"}
      </p>
      <p className="text-sm text-slate-400">
        {passed} of {scored} passed
      </p>
    </Link>
  );
}

function Answer({ result }: { result: RunResult | undefined }) {
  if (!result) return <span className="text-slate-500">—</span>;
  return (
    <div className="flex gap-2">
      <span className="mt-0.5 shrink-0">
        {result.passed === true && <Check aria-label="passed" className="size-4 text-emerald-400" />}
        {result.passed === false && <X aria-label="failed" className="size-4 text-rose-400" />}
      </span>
      <div className="min-w-0">
        <p className="whitespace-pre-wrap">
          {result.status === "failed" ? (
            <span className="text-rose-300">{result.error}</span>
          ) : (
            (result.output ?? "…")
          )}
        </p>
        {result.judge_reason && (
          <p className="mt-1 text-xs text-slate-400">{result.judge_reason}</p>
        )}
      </div>
    </div>
  );
}

export default function ComparePage() {
  const [params] = useSearchParams();
  const a = useRun(params.get("a") ?? "");
  const b = useRun(params.get("b") ?? "");
  const resultsA = useRunResults(a.data);
  const resultsB = useRunResults(b.data);
  const [onlyDiffs, setOnlyDiffs] = useState(true);

  if (a.isError || b.isError) {
    return <p className="text-rose-300">{(a.error ?? b.error)?.message}</p>;
  }
  if (!a.data || !b.data || !resultsA.data || !resultsB.data) {
    return <p className="text-slate-400">Loading…</p>;
  }
  if (a.data.dataset_version_id !== b.data.dataset_version_id) {
    return (
      <p className="text-slate-400">
        These runs used different dataset versions, so their items can't be lined up.{" "}
        <Link to="/runs" className="text-indigo-400 hover:underline">
          Pick two others
        </Link>
      </p>
    );
  }

  const byPosition = new Map(resultsB.data.map((r) => [r.position, r]));
  const rows = resultsA.data.map((left) => ({ left, right: byPosition.get(left.position) }));
  const aOnly = rows.filter((r) => r.left.passed === true && r.right?.passed === false).length;
  const bOnly = rows.filter((r) => r.left.passed === false && r.right?.passed === true).length;
  const differs = (r: (typeof rows)[number]) =>
    r.left.passed !== r.right?.passed || r.left.output !== r.right?.output;
  const shown = onlyDiffs ? rows.filter(differs) : rows;

  return (
    <div className="space-y-6">
      <div>
        <Link to="/runs" className="text-sm text-indigo-400 hover:underline">
          ← All runs
        </Link>
        <h1 className="mt-2 text-2xl font-bold">Compare runs</h1>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <RunCard label="A" run={a.data} results={resultsA.data} />
        <RunCard label="B" run={b.data} results={resultsB.data} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
        <p className="text-slate-300">
          Only A passed <span className="font-semibold">{aOnly}</span> · only B passed{" "}
          <span className="font-semibold">{bOnly}</span> · different answers{" "}
          <span className="font-semibold">{rows.filter(differs).length}</span> of {rows.length}
        </p>
        <label className="flex items-center gap-2 text-slate-400">
          <input
            type="checkbox"
            checked={onlyDiffs}
            onChange={(e) => setOnlyDiffs(e.target.checked)}
            className="accent-indigo-500"
          />
          Only show differences
        </label>
      </div>

      {shown.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-slate-800 p-10 text-center text-slate-400">
          Both runs gave the same answers.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-slate-800">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">#</th>
                <th className="px-4 py-3 font-medium">Input</th>
                <th className="px-4 py-3 font-medium">Expected</th>
                <th className="px-4 py-3 font-medium">A</th>
                <th className="px-4 py-3 font-medium">B</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {shown.map(({ left, right }) => (
                <tr
                  key={left.position}
                  className={`align-top ${left.passed !== right?.passed ? "bg-amber-950/20" : ""}`}
                >
                  <td className="px-4 py-3 text-slate-500">{left.position + 1}</td>
                  <td className="px-4 py-3 font-mono text-xs">{preview(left.input)}</td>
                  <td className="px-4 py-3">{preview(left.expected)}</td>
                  <td className="max-w-sm px-4 py-3">
                    <Answer result={left} />
                  </td>
                  <td className="max-w-sm px-4 py-3">
                    <Answer result={right} />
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
