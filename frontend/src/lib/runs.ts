import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "./api";
import type { Provider } from "./providerKeys";

export type Scorer = "exact_match" | "contains" | "llm_judge";

export const SCORER_LABEL: Record<Scorer, string> = {
  exact_match: "exact match",
  contains: "contains",
  llm_judge: "LLM judge",
};

export type RunStatus =
  | "queued"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled";

export type Run = {
  id: string;
  dataset_version_id: string;
  dataset_id: string;
  version: number;
  name: string;
  provider: Provider;
  model: string;
  prompt_template: string;
  params: { temperature?: number | null; max_tokens?: number };
  status: RunStatus;
  item_count: number;
  completed_count: number;
  failed_count: number;
  scorer: Scorer;
  passed_count: number;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
};

export type RunResult = {
  position: number;
  input: Record<string, unknown>;
  expected: unknown;
  status: "pending" | "succeeded" | "failed";
  output: string | null;
  error: string | null;
  latency_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  passed: boolean | null;
  judge_reason: string | null;
  judge_input_tokens: number | null;
  judge_output_tokens: number | null;
  /** The answer plus its judge call. null means unknown, not free. */
  cost_usd: number | null;
  /** A person's own verdict. It never changes `passed` or the score. */
  human_passed: boolean | null;
  human_note: string | null;
};

export type RunCreate = {
  dataset_id: string;
  version: number;
  name: string;
  provider: Provider;
  model: string;
  prompt_template: string;
  temperature: number | null;
  max_tokens: number;
  scorer: Scorer;
};

/** What answered: "openai/gpt-6-luna", or DocuMind with the start of its knowledge base's id. */
export function modelLabel(run: Pick<Run, "provider" | "model">): string {
  if (run.provider !== "documind") return `${run.provider}/${run.model}`;
  return `documind/${run.model.split("/")[1]?.slice(0, 8)}`;
}

const POLL_MS = 1500;

export function isActive(run: Pick<Run, "status"> | undefined): boolean {
  return run?.status === "queued" || run?.status === "running";
}

export function useRuns() {
  return useQuery({
    queryKey: ["runs"],
    queryFn: () => api<Run[]>("/runs"),
    refetchInterval: (query) =>
      query.state.data?.some(isActive) ? POLL_MS : false,
  });
}

export function useRun(id: string) {
  return useQuery({
    queryKey: ["runs", id],
    queryFn: () => api<Run>(`/runs/${id}`),
    // Poll the small run object only while the worker is busy with it.
    refetchInterval: (query) => (isActive(query.state.data) ? POLL_MS : false),
  });
}

export function useRunResults(run: Run | undefined) {
  // The key includes how many items are done, so the (bigger) results list is only
  // refetched when the run's counters actually moved, not on every poll.
  const done = run ? run.completed_count + run.failed_count : 0;
  return useQuery({
    queryKey: ["runs", run?.id, "results", done, run?.status],
    queryFn: () => api<RunResult[]>(`/runs/${run?.id}/results`),
    enabled: run !== undefined,
    placeholderData: keepPreviousData,
  });
}

/** Save your verdict on one answer, or clear it with null. */
export function useRateResult(runId: string, position: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (rating: { passed: boolean; note: string } | null) =>
      api<void>(
        `/runs/${runId}/results/${position}/rating`,
        rating ? { method: "PUT", body: JSON.stringify(rating) } : { method: "DELETE" },
      ),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["runs", runId, "results"] }),
  });
}

export function useStartRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: RunCreate) =>
      api<Run>("/runs", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["runs"] }),
  });
}
