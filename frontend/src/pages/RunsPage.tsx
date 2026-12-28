import { GitCompare } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import RunStatusBadge from "../components/RunStatusBadge";
import { Alert, Button, Empty, Loading, PageHeader, ScoreBar, Stat } from "../components/ui";
import { isActive, modelLabel, SCORER_LABEL, useRuns } from "../lib/runs";
import { relativeTime, scorePct } from "../lib/stats";

// One row per run from lg up; below that each run stacks, so its name always has room.
const COLUMNS =
  "lg:grid-cols-[1.5rem_minmax(0,1fr)_6rem_6rem_3.5rem_6rem_4.5rem] xl:grid-cols-[1.5rem_minmax(0,1fr)_7rem_10rem_4rem_6rem_6rem]";

export default function RunsPage() {
  const runs = useRuns();
  const navigate = useNavigate();
  const [picked, setPicked] = useState<string[]>([]);

  if (runs.isPending) return <Loading />;
  if (runs.isError) return <Alert>{runs.error.message}</Alert>;

  function toggle(id: string) {
    // Keep at most two: ticking a third drops the oldest pick.
    setPicked((current) =>
      current.includes(id) ? current.filter((p) => p !== id) : [...current, id].slice(-2),
    );
  }

  const [first, second] = picked.map((id) => runs.data.find((r) => r.id === id));
  const sameData =
    first !== undefined &&
    second !== undefined &&
    first.dataset_version_id === second.dataset_version_id;

  const scores = runs.data.map(scorePct).filter((s): s is number => s !== null);
  const mean = scores.length > 0 ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : null;
  // Errored items never got an answer, so they were not graded.
  const items = runs.data.reduce((n, r) => n + r.completed_count, 0);
  const active = runs.data.filter(isActive).length;

  let hint = "Tick two runs on the same dataset version to compare them";
  if (picked.length === 2 && !sameData) hint = "Those two used different dataset versions";
  if (sameData) hint = "Ready to compare";

  return (
    <>
      <PageHeader
        eyebrow="workspace"
        title="Runs"
        description="Every run is one model, one prompt and one scorer over a frozen dataset version."
      />

      {runs.data.length > 0 && (
        <div className="animate-rise grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Stat label="runs" value={runs.data.length} />
          <Stat label="mean score" value={mean === null ? "—" : `${mean}%`} tone="accent" />
          <Stat label="items graded" value={items.toLocaleString()} />
          <Stat
            label="active"
            value={active}
            sub={active > 0 ? "worker is busy" : "queue idle"}
            tone={active > 0 ? "accent" : "fg"}
          />
        </div>
      )}

      {runs.data.length === 0 ? (
        <Empty>No runs yet. Open a dataset and press Start run.</Empty>
      ) : (
        <section className="panel animate-rise overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-2.5">
            <span className={`text-xs ${picked.length === 2 && !sameData ? "text-accent" : "text-mute"}`}>
              {hint}
            </span>
            <Button
              size="sm"
              variant={sameData ? "primary" : "outline"}
              disabled={!sameData}
              onClick={() => navigate(`/compare?a=${picked[0]}&b=${picked[1]}`)}
            >
              <GitCompare className="size-3.5" /> Compare {picked.length}/2
            </Button>
          </div>

          <div className={`label-caps hidden gap-3 border-b border-line px-4 py-2 lg:grid ${COLUMNS}`}>
            <span />
            <span>run</span>
            <span>scorer</span>
            <span>results</span>
            <span className="text-right">score</span>
            <span>status</span>
            <span className="text-right">started</span>
          </div>

          <ul className="divide-y divide-line">
            {runs.data.map((run) => {
              const score = scorePct(run);
              const checked = picked.includes(run.id);
              return (
                <li
                  key={run.id}
                  className={`grid grid-cols-[1.5rem_minmax(0,1fr)] items-center gap-x-3 gap-y-2 px-4 py-3 transition ${COLUMNS} ${
                    checked ? "bg-accent/5" : "hover:bg-raised/50"
                  }`}
                >
                  <input
                    type="checkbox"
                    aria-label={`Compare ${run.name}`}
                    checked={checked}
                    onChange={() => toggle(run.id)}
                    className="size-3.5 accent-accent"
                  />
                  <Link to={`/runs/${run.id}`} className="min-w-0">
                    <p className="truncate text-sm font-medium hover:text-accent">{run.name}</p>
                    <p className="num truncate text-[11px] text-mute">
                      {modelLabel(run)} · v{run.version}
                    </p>
                  </Link>
                  <span className="num col-start-2 text-xs text-dim lg:col-start-auto">
                    {SCORER_LABEL[run.scorer]}
                  </span>
                  <div className="col-start-2 space-y-1 lg:col-start-auto">
                    <ScoreBar
                      passed={run.passed_count}
                      failed={run.completed_count - run.passed_count}
                      errored={run.failed_count}
                      total={run.item_count}
                    />
                    <p className="num text-[11px] text-mute">
                      {run.completed_count + run.failed_count}/{run.item_count} done
                    </p>
                  </div>
                  <span
                    className={`num col-start-2 text-lg lg:col-start-auto lg:text-right ${
                      score === null ? "text-mute" : score >= 50 ? "text-pass" : "text-fail"
                    }`}
                  >
                    {score === null ? "—" : `${score}%`}
                  </span>
                  <span className="col-start-2 lg:col-start-auto">
                    <RunStatusBadge status={run.status} />
                  </span>
                  <span className="num col-start-2 text-[11px] text-mute lg:col-start-auto lg:text-right">
                    {relativeTime(run.created_at)}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </>
  );
}
