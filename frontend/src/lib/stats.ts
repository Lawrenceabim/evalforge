import type { Run, RunResult } from "./runs";

export function preview(value: unknown): string {
  if (value === null || value === undefined) return "—";
  return typeof value === "string" ? value : JSON.stringify(value);
}

/** An item's input as people read it: just the text when there is one field, else "name: value". */
export function inputText(input: Record<string, unknown>, separator = "\n"): string {
  const fields = Object.entries(input);
  if (fields.length === 1) return preview(fields[0][1]);
  return fields.map(([name, value]) => `${name}: ${preview(value)}`).join(separator);
}

/** The expected answer as people read it. A list means any one of its answers is accepted. */
export function expectedText(expected: unknown): string {
  if (!Array.isArray(expected)) return preview(expected);
  return expected.filter((answer) => answer !== null).map(preview).join(" or ") || "—";
}

/** Percent of scored items that passed, or null before anything is scored. */
export function scorePct(run: Pick<Run, "passed_count" | "completed_count">): number | null {
  return run.completed_count > 0
    ? Math.round((run.passed_count / run.completed_count) * 100)
    : null;
}

export function percentile(values: number[], p: number): number | null {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1);
  return sorted[Math.max(0, index)];
}

export type Verdict = "pass" | "fail" | "error" | "pending" | "unscored";

export function verdictOf(result: RunResult): Verdict {
  if (result.status === "pending") return "pending";
  if (result.status === "failed") return "error";
  if (result.passed === true) return "pass";
  if (result.passed === false) return "fail";
  return "unscored";
}

export const VERDICT_CELL: Record<Verdict, string> = {
  pass: "bg-pass",
  fail: "bg-fail",
  error: "bg-fail/30 ring-1 ring-inset ring-fail/70",
  pending: "bg-pending animate-blink",
  unscored: "bg-line-strong",
};

export function relativeTime(iso: string): string {
  const seconds = (Date.now() - new Date(iso).getTime()) / 1000;
  if (seconds < 60) return "just now";
  const units: [number, string][] = [
    [60 * 60 * 24 * 30, "mo"],
    [60 * 60 * 24, "d"],
    [60 * 60, "h"],
    [60, "m"],
  ];
  for (const [size, unit] of units) {
    if (seconds >= size) return `${Math.floor(seconds / size)}${unit} ago`;
  }
  return "just now";
}

export function duration(start: string | null, end: string | null): string | null {
  if (!start || !end) return null;
  const ms = new Date(end).getTime() - new Date(start).getTime();
  if (ms < 1000) return `${ms} ms`;
  const s = ms / 1000;
  return s < 60 ? `${s.toFixed(1)} s` : `${Math.floor(s / 60)}m ${Math.round(s % 60)}s`;
}

/**
 * What a run cost, as far as we know. `missing` counts calls without a known cost: the model has
 * no known price, or the run is older than the counting of judge tokens.
 */
export function costOf(results: RunResult[]): { usd: number | null; missing: number } {
  const known = results.flatMap((r) => (r.cost_usd != null ? [r.cost_usd] : []));
  let missing = 0;
  for (const r of results) {
    if (r.status !== "succeeded") continue;
    if (r.cost_usd == null) missing += 1;
    if (r.judge_reason && r.judge_input_tokens == null) missing += 1;
  }
  return { usd: known.length > 0 ? known.reduce((a, b) => a + b, 0) : null, missing };
}

/** Runs often cost a fraction of a cent, and "$0.00" would look like free. */
export function money(usd: number): string {
  if (usd === 0) return "$0";
  if (usd < 0.0001) return "<$0.0001";
  return `$${usd.toFixed(usd >= 1 ? 2 : 4)}`;
}

/** True when the scorer and the person both gave a verdict, and not the same one. */
export function disagrees(r: RunResult): boolean {
  return r.passed != null && r.human_passed != null && r.passed !== r.human_passed;
}

export function agreementOf(results: RunResult[]) {
  const rated = results.filter((r) => r.passed != null && r.human_passed != null);
  const wrong = rated.filter(disagrees);
  const wronglyPassed = wrong.filter((r) => r.passed).length;
  return {
    rated: rated.length,
    agreed: rated.length - wrong.length,
    wronglyPassed,
    wronglyFailed: wrong.length - wronglyPassed,
    pct: rated.length > 0 ? Math.round(((rated.length - wrong.length) / rated.length) * 100) : null,
  };
}
