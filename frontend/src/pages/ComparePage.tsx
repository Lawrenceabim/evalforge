import { ArrowRight } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import { Alert, Empty, Loading, PageHeader, Toggle } from "../components/ui";
import { modelLabel, SCORER_LABEL, useRun, useRunResults, type Run, type RunResult } from "../lib/runs";
import { costOf, expectedText, inputText, money, percentile, VERDICT_CELL, verdictOf } from "../lib/stats";

function scoreOf(results: RunResult[]): { passed: number; scored: number; pct: number | null } {
  const scored = results.filter((r) => r.passed !== null);
  const passed = scored.filter((r) => r.passed).length;
  return {
    passed,
    scored: scored.length,
    pct: scored.length > 0 ? Math.round((passed / scored.length) * 100) : null,
  };
}

function RunCard({ label, run, results }: { label: "A" | "B"; run: Run; results: RunResult[] }) {
  const { passed, scored, pct } = scoreOf(results);
  const cost = costOf(results);
  const p50 = percentile(
    results.flatMap((r) => (r.latency_ms != null ? [r.latency_ms] : [])),
    50,
  );
  return (
    <Link to={`/runs/${run.id}`} className="panel group block p-4 transition hover:border-line-strong">
      <div className="flex items-center gap-2">
        <span className="num grid size-5 place-items-center rounded bg-raised text-[11px] text-accent">
          {label}
        </span>
        <span className="truncate text-sm font-medium group-hover:text-accent">{run.name}</span>
      </div>
      <p className="num mt-1 truncate text-[11px] text-mute">
        {modelLabel(run)} · {SCORER_LABEL[run.scorer]}
      </p>
      <div className="mt-4 flex items-baseline gap-2">
        <span
          className={`num text-4xl ${pct === null ? "text-mute" : pct >= 50 ? "text-pass" : "text-fail"}`}
        >
          {pct === null ? "—" : `${pct}%`}
        </span>
        <span className="num text-xs text-mute">
          {passed}/{scored}
        </span>
      </div>
      <p className="num mt-2 text-[11px] text-mute">
        {p50 === null ? "—" : `${p50} ms`} median ·{" "}
        {cost.usd === null ? "cost unknown" : `${money(cost.usd)} est. cost`}
        {cost.usd !== null && cost.missing > 0 && ` + ${cost.missing} calls of unknown cost`}
      </p>
    </Link>
  );
}

function Answer({ result }: { result: RunResult | undefined }) {
  if (!result) return <span className="text-mute">—</span>;
  const verdict = verdictOf(result);
  return (
    <div className="flex gap-2.5">
      <span className={`mt-1 size-2.5 shrink-0 rounded-[2px] ${VERDICT_CELL[verdict]}`} />
      <div className="min-w-0 space-y-1">
        <p className="whitespace-pre-wrap">
          {result.status === "failed" ? (
            <span className="text-fail">{result.error}</span>
          ) : (
            (result.output ?? "…")
          )}
        </p>
        {result.judge_reason && (
          <p className="border-l border-line-strong pl-2 text-xs text-mute italic">
            {result.judge_reason}
          </p>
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

  if (a.isError || b.isError) return <Alert>{(a.error ?? b.error)?.message}</Alert>;
  if (!a.data || !b.data || !resultsA.data || !resultsB.data) return <Loading />;
  if (a.data.dataset_version_id !== b.data.dataset_version_id) {
    return (
      <Empty>
        These runs used different dataset versions, so their items can't be lined up.{" "}
        <Link to="/runs" className="text-accent hover:underline">
          Pick two others
        </Link>
      </Empty>
    );
  }

  const byPosition = new Map(resultsB.data.map((r) => [r.position, r]));
  const rows = resultsA.data.map((left) => ({ left, right: byPosition.get(left.position) }));
  const aOnly = rows.filter((r) => r.left.passed === true && r.right?.passed === false).length;
  const bOnly = rows.filter((r) => r.left.passed === false && r.right?.passed === true).length;
  const flipped = (r: (typeof rows)[number]) => r.left.passed !== r.right?.passed;
  const differs = (r: (typeof rows)[number]) => flipped(r) || r.left.output !== r.right?.output;
  const shown = onlyDiffs ? rows.filter(differs) : rows;
  const scoreA = scoreOf(resultsA.data).pct;
  const scoreB = scoreOf(resultsB.data).pct;
  const delta = scoreA !== null && scoreB !== null ? scoreB - scoreA : null;

  return (
    <>
      <PageHeader
        back={{ to: "/runs", label: "All runs" }}
        eyebrow={`compare · dataset v${a.data.version}`}
        title={
          <span className="flex flex-wrap items-baseline gap-x-3">
            {a.data.name}
            <span className="num text-base font-normal text-mute">vs</span>
            {b.data.name}
          </span>
        }
        description="Same items, two runs. Cells that changed colour are where the runs disagree."
      />

      <div className="animate-rise grid grid-cols-1 items-stretch gap-3 lg:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
        <RunCard label="A" run={a.data} results={resultsA.data} />
        <div className="panel flex flex-col items-center justify-center gap-1 px-6 py-3">
          <ArrowRight className="size-4 text-mute" />
          <span
            className={`num text-2xl ${
              delta === null || delta === 0 ? "text-dim" : delta > 0 ? "text-pass" : "text-fail"
            }`}
          >
            {delta === null ? "—" : `${delta > 0 ? "+" : ""}${delta}`}
          </span>
          <span className="label-caps">points</span>
        </div>
        <RunCard label="B" run={b.data} results={resultsB.data} />
      </div>

      <section className="panel animate-rise space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="label-caps">item by item</span>
          <span className="num flex flex-wrap gap-4 text-[11px] text-mute">
            <span>
              only A passed <span className="text-fg">{aOnly}</span>
            </span>
            <span>
              only B passed <span className="text-fg">{bOnly}</span>
            </span>
            <span>
              different answers <span className="text-fg">{rows.filter(differs).length}</span>/
              {rows.length}
            </span>
          </span>
        </div>
        <div className="overflow-x-auto pb-1">
          <div className="inline-grid auto-cols-[1rem] grid-flow-col grid-rows-[1rem_1rem_0.375rem] gap-1">
            {rows.map((row) => (
              <a
                key={row.left.position}
                href={`#item-${row.left.position}`}
                title={`#${row.left.position + 1}`}
                className="contents"
                onClick={(event) => {
                  event.preventDefault();
                  if (!differs(row)) setOnlyDiffs(false);
                  requestAnimationFrame(() =>
                    document
                      .getElementById(`item-${row.left.position}`)
                      ?.scrollIntoView({ behavior: "smooth", block: "center" }),
                  );
                }}
              >
                <span className={`rounded-[3px] ${VERDICT_CELL[verdictOf(row.left)]}`} />
                <span
                  className={`rounded-[3px] ${row.right ? VERDICT_CELL[verdictOf(row.right)] : "bg-line"}`}
                />
                <span className={`rounded-full ${flipped(row) ? "bg-accent" : ""}`} />
              </a>
            ))}
          </div>
        </div>
        <p className="num text-[11px] text-mute">
          top row A · bottom row B · <span className="text-accent">▪</span> verdict flipped
        </p>
      </section>

      <div className="flex justify-end">
        <Toggle checked={onlyDiffs} onChange={setOnlyDiffs} label="Only show differences" />
      </div>

      {shown.length === 0 ? (
        <Empty>Both runs gave the same answers.</Empty>
      ) : (
        <section className="panel overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="label-caps">
              <tr className="border-b border-line">
                <th className="px-4 py-2 font-normal">#</th>
                <th className="px-4 py-2 font-normal">input</th>
                <th className="px-4 py-2 font-normal">expected</th>
                <th className="px-4 py-2 font-normal">
                  <span className="text-accent">A</span> · {a.data.name}
                </th>
                <th className="px-4 py-2 font-normal">
                  <span className="text-accent">B</span> · {b.data.name}
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {shown.map((row) => (
                <tr
                  key={row.left.position}
                  id={`item-${row.left.position}`}
                  className={`scroll-mt-6 align-top ${flipped(row) ? "bg-accent/5" : ""}`}
                >
                  <td className="num px-4 py-3 text-xs text-mute">
                    {flipped(row) && <span className="mr-1 text-accent">▪</span>}
                    {row.left.position + 1}
                  </td>
                  <td className="max-w-56 px-4 py-3 whitespace-pre-wrap text-dim">
                    {inputText(row.left.input)}
                  </td>
                  <td className="px-4 py-3">{expectedText(row.left.expected)}</td>
                  <td className="max-w-sm px-4 py-3">
                    <Answer result={row.left} />
                  </td>
                  <td className="max-w-sm px-4 py-3">
                    <Answer result={row.right} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
