import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";

import { useProviderKeys, type Provider } from "../lib/providerKeys";
import { useStartRun, type Run, type Scorer } from "../lib/runs";

const DEFAULT_MODEL: Record<Provider, string> = {
  anthropic: "claude-haiku-5-5",
  openai: "gpt-5-mini",
};

const inputClass =
  "w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 focus:border-indigo-500 focus:outline-none";

type Props = {
  datasetId: string;
  version: number;
  variables: string[];
  onCancel: () => void;
  /** Prefill every setting from an earlier run ("Run again"). */
  initial?: Run;
};

export default function StartRunForm({
  datasetId,
  version,
  variables,
  onCancel,
  initial,
}: Props) {
  const navigate = useNavigate();
  const keys = useProviderKeys();
  const start = useStartRun();
  const savedProviders = keys.data?.map((key) => key.provider) ?? [];

  const [provider, setProvider] = useState<Provider | null>(
    initial?.provider ?? null,
  );
  const chosen = provider ?? savedProviders[0] ?? null;
  const [model, setModel] = useState(initial?.model ?? "");
  const [name, setName] = useState("");
  const [template, setTemplate] = useState(
    initial?.prompt_template ??
      (variables.length > 0 ? variables.map((v) => `{${v}}`).join("\n") : ""),
  );
  const [temperature, setTemperature] = useState(
    initial?.params.temperature != null
      ? String(initial.params.temperature)
      : "",
  );
  const [maxTokens, setMaxTokens] = useState(
    String(initial?.params.max_tokens ?? 2048),
  );
  const [scorer, setScorer] = useState<Scorer>(
    initial?.scorer ?? "exact_match",
  );

  if (keys.isPending) return <p className="text-slate-400">Loading…</p>;
  if (chosen === null) {
    return (
      <p className="rounded-2xl border border-dashed border-slate-800 p-6 text-slate-400">
        Add an OpenAI or Anthropic API key in{" "}
        <Link to="/settings" className="text-indigo-400 hover:underline">
          Settings
        </Link>{" "}
        before starting a run.
      </p>
    );
  }

  const modelName = model || DEFAULT_MODEL[chosen];

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (chosen === null) return;
    start.mutate(
      {
        dataset_id: datasetId,
        version,
        name: name || `${modelName} on v${version}`,
        provider: chosen,
        model: modelName,
        prompt_template: template,
        temperature:
          chosen === "openai" && temperature !== ""
            ? Number(temperature)
            : null,
        max_tokens: Number(maxTokens),
        scorer,
      },
      { onSuccess: (run) => navigate(`/runs/${run.id}`) },
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-5"
    >
      <h2 className="font-semibold">
        {initial ? "Run again" : "Start a run"} on v{version}
      </h2>

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="space-y-1 text-sm">
          <span className="text-slate-400">Provider</span>
          <select
            value={chosen}
            onChange={(e) => setProvider(e.target.value as Provider)}
            className={inputClass}
          >
            {savedProviders.map((p) => (
              <option key={p} value={p}>
                {p === "openai" ? "OpenAI" : "Anthropic"}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1 text-sm">
          <span className="text-slate-400">Model</span>
          <input
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder={DEFAULT_MODEL[chosen]}
            className={inputClass}
          />
        </label>
        <label className="space-y-1 text-sm sm:col-span-2">
          <span className="text-slate-400">Run name (optional)</span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={`${modelName} on v${version}`}
            maxLength={100}
            className={inputClass}
          />
        </label>
      </div>

      <label className="block space-y-1 text-sm">
        <span className="text-slate-400">Prompt template</span>
        <textarea
          value={template}
          onChange={(e) => setTemplate(e.target.value)}
          rows={5}
          required
          className={`${inputClass} font-mono text-xs`}
        />
        {variables.length > 0 && (
          <span className="block text-xs text-slate-500">
            Each item fills in: {variables.map((v) => `{${v}}`).join(", ")}
          </span>
        )}
      </label>

      <div className="grid gap-4 sm:grid-cols-2">
        {chosen === "openai" && (
          <label className="space-y-1 text-sm">
            <span className="text-slate-400">
              Temperature (empty = model default)
            </span>
            <input
              type="number"
              min={0}
              max={2}
              step={0.1}
              value={temperature}
              onChange={(e) => setTemperature(e.target.value)}
              className={inputClass}
            />
          </label>
        )}
        <label className="space-y-1 text-sm">
          <span className="text-slate-400">Scoring</span>
          <select
            value={scorer}
            onChange={(e) => setScorer(e.target.value as Scorer)}
            className={inputClass}
          >
            <option value="exact_match">
              Exact match (answer is the expected value)
            </option>
            <option value="contains">
              Contains (expected value appears in the answer)
            </option>
            <option value="llm_judge">
              LLM judge (the same model grades each answer)
            </option>
          </select>
          {scorer === "llm_judge" && (
            <span className="block text-xs text-slate-500">
              About twice the API calls: one to answer, one to grade.
            </span>
          )}
        </label>
        <label className="space-y-1 text-sm">
          <span className="text-slate-400">Max tokens</span>
          <input
            type="number"
            min={1}
            max={8192}
            value={maxTokens}
            onChange={(e) => setMaxTokens(e.target.value)}
            required
            className={inputClass}
          />
        </label>
      </div>

      {start.error && (
        <p
          role="alert"
          className="rounded-lg bg-rose-950 px-3 py-2 text-sm text-rose-300"
        >
          {start.error.message}
        </p>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={start.isPending}
          className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold hover:bg-indigo-500 disabled:opacity-50"
        >
          {start.isPending ? "Starting…" : "Start run"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-lg border border-slate-700 px-4 py-2 hover:bg-slate-800"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
