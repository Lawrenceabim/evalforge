import { ChevronLeft, ChevronRight, Download, RotateCcw } from "lucide-react";
import { Fragment, useEffect, useState } from "react";
import { useParams } from "react-router";

import RatingBox from "../components/RatingBox";
import RunStatusBadge from "../components/RunStatusBadge";
import StartRunForm from "../components/StartRunForm";
import { Alert, Button, DownloadLink, Kbd, Loading, PageHeader, ScoreBar, Stat } from "../components/ui";
import { useMe } from "../lib/auth";
import { isActive, modelLabel, SCORER_LABEL, useRun, useRunResults, type RunResult } from "../lib/runs";
import {
  agreementOf,
  costOf,
  disagrees,
  duration,
  expectedText,
  inputText,
  money,
  percentile,
  VERDICT_CELL,
  verdictOf,
  type Verdict,
} from "../lib/stats";

type Filter = "all" | "pass" | "fail" | "error" | "disagree";

const VERDICT_TEXT: Record<Verdict, string> = {
  pass: "text-pass border-pass/40 bg-pass/10",
  fail: "text-fail border-fail/40 bg-fail/10",
  error: "text-fail border-fail/40",
  pending: "text-dim border-line-strong",
  unscored: "text-dim border-line-strong",
};

function VerdictChip({ verdict }: { verdict: Verdict }) {
  return (
    <span className={`num rounded border px-1.5 py-0.5 text-[10px] uppercase ${VERDICT_TEXT[verdict]}`}>
      {verdict}
    </span>
  );
}

function Field({ label, children }: { label: string; children: string }) {
  return (
    <div className="space-y-1">
      <div className="label-caps">{label}</div>
      <pre className="max-h-48 overflow-auto rounded-md border border-line bg-base px-3 py-2 font-sans text-xs whitespace-pre-wrap text-fg">
        {children}
      </pre>
    </div>
  );
}

function outputText(result: RunResult): string {
  if (result.status === "failed") return result.error ?? "Unknown error";
  if (result.status === "pending") return "…";
  return result.output ?? "";
}

/** Everything about one graded item, in full. Without `runId` (the demo) it can't be rated. */
function ItemDetails({ result, runId }: { result: RunResult; runId?: string }) {
  const verdict = verdictOf(result);
  return (
    <>
      <Field label="input">{inputText(result.input)}</Field>
      <Field label="expected">{expectedText(result.expected)}</Field>
      <Field label={result.status === "failed" ? "error" : "output"}>{outputText(result)}</Field>

      {result.judge_reason && (
        <div className="space-y-1">
          <div className="label-caps">judge says</div>
          <p
            className={`border-l-2 pl-3 text-sm text-dim italic ${
              verdict === "pass" ? "border-pass" : "border-fail"
            }`}
          >
            {result.judge_reason}
          </p>
        </div>
      )}

      {runId && result.status === "succeeded" && (
        <RatingBox key={result.position} runId={runId} result={result} />
      )}
      {!runId && result.human_passed != null && (
        <Field label="human verdict">
          {(result.human_passed ? "Pass" : "Fail") +
            (result.human_note ? `: ${result.human_note}` : "")}
        </Field>
      )}

      <div className="num flex flex-wrap gap-x-4 gap-y-1 border-t border-line pt-3 text-[11px] whitespace-nowrap text-mute">
        <span>{result.latency_ms != null ? `${result.latency_ms} ms` : "— ms"}</span>
        <span>
          {result.input_tokens != null
            ? `${result.input_tokens} → ${result.output_tokens ?? 0} tok`
            : "— tok"}
        </span>
        {result.judge_input_tokens != null && (
          <span>
            judge {result.judge_input_tokens} → {result.judge_output_tokens ?? 0} tok
          </span>
        )}
        {result.cost_usd != null && <span>{money(result.cost_usd)}</span>}
      </div>
    </>
  );
}

function Inspector({
  result,
  runId,
  index,
  count,
  onStep,
}: {
  result: RunResult | undefined;
  runId?: string;
  index: number;
  count: number;
  onStep: (delta: number) => void;
}) {
  if (!result) {
    return <p className="p-5 text-sm text-mute">Results appear here as the worker grades them.</p>;
  }
  const verdict = verdictOf(result);
  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center gap-2">
        <span className="num text-sm text-fg">#{result.position + 1}</span>
        <VerdictChip verdict={verdict} />
        <span className="num ml-auto text-[11px] text-mute">
          {index + 1}/{count}
        </span>
        <button
          type="button"
          aria-label="Previous item"
          onClick={() => onStep(-1)}
          className="rounded p-1 text-mute hover:bg-raised hover:text-fg"
        >
          <ChevronLeft className="size-4" />
        </button>
        <button
          type="button"
          aria-label="Next item"
          onClick={() => onStep(1)}
          className="rounded p-1 text-mute hover:bg-raised hover:text-fg"
        >
          <ChevronRight className="size-4" />
        </button>
      </div>

      <ItemDetails result={result} runId={runId} />
    </div>
  );
}

export default function RunPage() {
  const { runId = "" } = useParams();
  const me = useMe();
  const run = useRun(runId);
  const results = useRunResults(run.data);
  const [again, setAgain] = useState(false);
  const [picked, setPicked] = useState<number | null>(null);
  // Whether the selected row is open in the table, showing the item in full.
  const [expanded, setExpanded] = useState(false);
  const [filter, setFilter] = useState<Filter>("all");

  const rows = results.data;
  // Until the user picks one, inspect the first miss: that's usually what you came to see.
  const firstMiss = rows?.find((x) => ["fail", "error"].includes(verdictOf(x)));
  const selected = picked ?? firstMiss?.position ?? rows?.[0]?.position ?? null;
  const index = rows ? rows.findIndex((x) => x.position === selected) : -1;

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const el = event.target as HTMLElement;
      if (!rows || rows.length === 0) return;
      if (["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName)) return;
      const delta = ({ j: 1, ArrowRight: 1, k: -1, ArrowLeft: -1 } as Record<string, number>)[
        event.key
      ];
      if (!delta) return;
      setPicked(rows[(Math.max(index, 0) + delta + rows.length) % rows.length].position);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [rows, index]);

  if (run.isPending) return <Loading />;
  if (run.isError) return <Alert>{run.error.message}</Alert>;

  const r = run.data;
  const all = rows ?? [];
  const done = r.completed_count + r.failed_count;
  const scored = all.filter((x) => x.passed !== null).length;
  const score = scored > 0 ? Math.round((r.passed_count / scored) * 100) : null;
  const latencies = all.flatMap((x) => (x.latency_ms != null ? [x.latency_ms] : []));
  const maxLatency = Math.max(1, ...latencies);
  const tokensIn = all.reduce((n, x) => n + (x.input_tokens ?? 0) + (x.judge_input_tokens ?? 0), 0);
  const tokensOut = all.reduce((n, x) => n + (x.output_tokens ?? 0) + (x.judge_output_tokens ?? 0), 0);
  const counts: Partial<Record<Verdict, number>> = {};
  for (const x of all) counts[verdictOf(x)] = (counts[verdictOf(x)] ?? 0) + 1;
  const cost = costOf(all);
  const agreement = agreementOf(all);
  const editable = me.data && !me.data.read_only ? r.id : undefined;
  const filters: Filter[] = ["all", "pass", "fail", "error"];
  if (agreement.rated > 0) filters.push("disagree");
  const matches = (x: RunResult, f: Filter) =>
    f === "all" || (f === "disagree" ? disagrees(x) : verdictOf(x) === f);
  const shown = all.filter((x) => matches(x, filter));
  const step = (delta: number) => {
    if (all.length === 0) return;
    setPicked(all[(Math.max(index, 0) + delta + all.length) % all.length].position);
  };
  const p50 = percentile(latencies, 50);
  const p95 = percentile(latencies, 95);

  return (
    <>
      <PageHeader
        back={{ to: "/runs", label: "All runs" }}
        eyebrow={
          <span className="flex items-center gap-3">
            run · {r.id.slice(0, 8)} <RunStatusBadge status={r.status} />
          </span>
        }
        title={r.name}
        description={
          <span className="num text-xs">
            {modelLabel(r)} · {SCORER_LABEL[r.scorer]} · dataset v{r.version}
            {r.params.max_tokens != null && ` · max ${r.params.max_tokens} tok`}
            {r.params.temperature != null && ` · temp ${r.params.temperature}`}
          </span>
        }
        actions={
          !isActive(r) && (
            <>
              <DownloadLink href={`/api/runs/${r.id}/report.html`}>
                <Download className="size-3.5" /> Report
              </DownloadLink>
              <DownloadLink href={`/api/runs/${r.id}/results.csv`}>
                <Download className="size-3.5" /> CSV
              </DownloadLink>
              {!me.data?.read_only && !again && (
                <Button size="sm" onClick={() => setAgain(true)}>
                  <RotateCcw className="size-3.5" /> Run again
                </Button>
              )}
            </>
          )
        }
      />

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

      {r.error && <Alert>{r.error}</Alert>}

      <div className="animate-rise space-y-2">
        <div className="num flex justify-between text-[11px] text-mute">
          <span>
            {done}/{r.item_count} items · {r.completed_count} answered · {r.failed_count} errored
          </span>
          {isActive(r) && <span className="text-accent">grading…</span>}
        </div>
        <ScoreBar
          passed={r.passed_count}
          failed={r.completed_count - r.passed_count}
          errored={r.failed_count}
          total={r.item_count}
          className="h-1"
        />
      </div>

      <div className="animate-rise grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-6">
        <Stat
          label="score"
          value={score === null ? "—" : `${score}%`}
          sub={`${r.passed_count}/${scored} passed`}
          tone={score === null ? "fg" : score >= 50 ? "pass" : "fail"}
        />
        <Stat label="errors" value={r.failed_count} tone={r.failed_count > 0 ? "fail" : "fg"} />
        <Stat
          label="latency p50"
          value={p50 === null ? "—" : `${p50} ms`}
          sub={`p95 ${p95 ?? "—"} ms`}
        />
        <Stat
          label="tokens"
          value={r.provider === "documind" ? "—" : (tokensIn + tokensOut).toLocaleString()}
          sub={r.provider === "documind" ? "not reported" : `${tokensIn} in · ${tokensOut} out`}
        />
        <Stat
          label="est. cost"
          value={cost.usd === null ? "—" : money(cost.usd)}
          sub={
            cost.usd === null
              ? "unknown"
              : cost.missing > 0
                ? `+ ${cost.missing} calls of unknown cost`
                : "at list prices"
          }
        />
        <Stat label="wall time" value={duration(r.started_at, r.finished_at) ?? "—"} />
      </div>

      {(agreement.pct !== null || (editable && scored > 0)) && (
        <div className="panel animate-rise flex flex-wrap items-baseline gap-x-4 gap-y-1 px-4 py-3">
          <span className="label-caps">agrees with {editable ? "you" : "human ratings"}</span>
          {agreement.pct === null ? (
            <span className="text-xs text-dim">
              Mark a few answers Pass or Fail yourself to see how often the{" "}
              {SCORER_LABEL[r.scorer]} scorer agrees with you. Your verdicts don't change the score.
            </span>
          ) : (
            <>
              <span className="num text-lg text-accent">{agreement.pct}%</span>
              <span className="num text-xs text-mute">
                {agreement.agreed}/{agreement.rated} rated answers · {agreement.wronglyPassed}{" "}
                wrongly passed · {agreement.wronglyFailed} wrongly failed
              </span>
            </>
          )}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-[1fr_24rem]">
        <section className="panel animate-rise space-y-5 self-start p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="label-caps">items · one cell each</span>
            <span className="num flex flex-wrap items-center gap-3 text-[11px] text-mute">
              {(["pass", "fail", "error", "pending"] as const).map((v) => (
                <span key={v} className="inline-flex items-center gap-1.5">
                  <span className={`size-2.5 rounded-[2px] ${VERDICT_CELL[v]}`} /> {v}{" "}
                  {counts[v] ?? 0}
                </span>
              ))}
            </span>
          </div>

          <div className="flex flex-wrap gap-1">
            {all.map((x) => (
              <button
                key={x.position}
                type="button"
                title={`#${x.position + 1} · ${verdictOf(x)}${x.latency_ms != null ? ` · ${x.latency_ms} ms` : ""}`}
                aria-label={`Item ${x.position + 1}, ${verdictOf(x)}`}
                onClick={() => setPicked(x.position)}
                className={`size-4 rounded-[3px] transition hover:scale-125 ${VERDICT_CELL[verdictOf(x)]} ${
                  x.position === selected ? "ring-2 ring-accent ring-offset-2 ring-offset-panel" : ""
                }`}
              />
            ))}
          </div>

          {latencies.length > 0 && (
            <div className="space-y-1.5">
              <span className="label-caps">latency per item · max {maxLatency} ms</span>
              <div className="flex h-14 items-end gap-px">
                {all.map((x) => (
                  <div
                    key={x.position}
                    onClick={() => setPicked(x.position)}
                    className={`min-w-0.5 flex-1 cursor-pointer rounded-t-[1px] transition-all ${
                      x.position === selected
                        ? "bg-accent"
                        : verdictOf(x) === "pass"
                          ? "bg-pass/50"
                          : "bg-fail/50"
                    }`}
                    style={{ height: `${Math.max(4, ((x.latency_ms ?? 0) / maxLatency) * 100)}%` }}
                  />
                ))}
              </div>
            </div>
          )}

          <p className="num flex items-center gap-2 text-[11px] text-mute">
            <Kbd>j</Kbd>
            <Kbd>k</Kbd> step through items
          </p>
        </section>

        <aside className="panel animate-rise self-start lg:sticky lg:top-6">
          <Inspector
            result={index >= 0 ? all[index] : undefined}
            runId={editable}
            index={Math.max(index, 0)}
            count={all.length}
            onStep={step}
          />
        </aside>
      </div>

      <details className="panel px-4 py-3 text-sm">
        <summary className="label-caps cursor-pointer">prompt template</summary>
        <pre className="mt-3 font-mono text-xs whitespace-pre-wrap text-dim">
          {r.prompt_template}
        </pre>
      </details>

      {all.length > 0 && (
        <section className="panel overflow-hidden">
          <div className="flex gap-1 border-b border-line px-3 py-2">
            {filters.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setFilter(f)}
                className={`num rounded px-2.5 py-1 text-[11px] uppercase transition ${
                  filter === f ? "bg-raised text-fg" : "text-mute hover:text-dim"
                }`}
              >
                {f} {all.filter((x) => matches(x, f)).length}
              </button>
            ))}
          </div>
          <div className="@container overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="label-caps">
                <tr className="border-b border-line">
                  <th className="px-4 py-2 font-normal">#</th>
                  <th className="px-4 py-2 font-normal">input</th>
                  <th className="px-4 py-2 font-normal">expected</th>
                  <th className="px-4 py-2 font-normal">output</th>
                  <th className="px-4 py-2 font-normal">verdict</th>
                  <th className="px-4 py-2 text-right font-normal">ms</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {shown.map((x) => {
                  const open = expanded && x.position === selected;
                  return (
                    <Fragment key={x.position}>
                      <tr
                        onClick={() => {
                          setPicked(x.position);
                          setExpanded(!open);
                        }}
                        className={`cursor-pointer align-top transition ${
                          x.position === selected ? "bg-accent/5" : "hover:bg-raised/50"
                        }`}
                      >
                        <td className="num px-4 py-2.5 text-xs text-mute">{x.position + 1}</td>
                        <td className="max-w-80 px-4 py-2.5">
                          {/* A real button for the keyboard; its click bubbles up to the row. */}
                          <button
                            type="button"
                            aria-expanded={open}
                            className="flex w-full cursor-pointer items-center gap-2 text-left"
                          >
                            <ChevronRight
                              className={`size-3.5 shrink-0 text-mute transition ${open ? "rotate-90" : ""}`}
                            />
                            <span className="truncate">{inputText(x.input, " · ")}</span>
                          </button>
                        </td>
                        <td className="max-w-40 truncate px-4 py-2.5">{expectedText(x.expected)}</td>
                        <td className="max-w-80 truncate px-4 py-2.5 text-dim">
                          {x.status === "failed" ? (
                            <span className="text-fail">{x.error}</span>
                          ) : (
                            (x.output ?? "…")
                          )}
                        </td>
                        <td className="px-4 py-2.5">
                          <VerdictChip verdict={verdictOf(x)} />
                          {x.human_passed != null && (
                            <span
                              className={`num mt-1 block text-[10px] ${disagrees(x) ? "text-accent" : "text-mute"}`}
                            >
                              human: {x.human_passed ? "pass" : "fail"}
                            </span>
                          )}
                        </td>
                        <td className="num px-4 py-2.5 text-right text-xs text-mute">
                          {x.latency_ms ?? "—"}
                        </td>
                      </tr>
                      {open && (
                        <tr className="bg-accent/5">
                          <td colSpan={6} className="p-0">
                            {/* As wide as the visible table, so nothing hides off-screen on a phone. */}
                            <div className="sticky left-0 w-[100cqw] space-y-4 p-4">
                              <ItemDetails result={x} runId={editable} />
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
