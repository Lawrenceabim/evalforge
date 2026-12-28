import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";

import { knowledgeBaseIn } from "../lib/documind";
import { useAvailableProviders, useProviderKeys, type Provider } from "../lib/providerKeys";
import { useStartRun, type Run, type Scorer } from "../lib/runs";
import { Alert, Button, Empty, Loading } from "./ui";

const DEFAULT_MODEL: Record<Exclude<Provider, "documind">, string> = {
  anthropic: "claude-haiku-5-5",
  openai: "gpt-5-mini",
};

const SCORERS: { id: Scorer; name: string; note: string }[] = [
  { id: "exact_match", name: "exact_match", note: "answer equals the expected value" },
  { id: "contains", name: "contains", note: "expected value appears as a whole word" },
  { id: "llm_judge", name: "llm_judge", note: "the model grades each answer, ~2× calls" },
];

type Props = {
  datasetId: string;
  version: number;
  variables: string[];
  onCancel: () => void;
  /** Prefill every setting from an earlier run ("Run again"). */
  initial?: Run;
};

export default function StartRunForm({ datasetId, version, variables, onCancel, initial }: Props) {
  const navigate = useNavigate();
  const keys = useProviderKeys();
  const start = useStartRun();
  const available = useAvailableProviders();
  const savedProviders =
    keys.data?.map((key) => key.provider).filter((p) => available.includes(p)) ?? [];

  const [provider, setProvider] = useState<Provider | null>(initial?.provider ?? null);
  const chosen = provider ?? savedProviders[0] ?? null;
  const [model, setModel] = useState(initial?.model ?? "");
  const [name, setName] = useState("");
  const [template, setTemplate] = useState(
    initial?.prompt_template ??
      (variables.length > 0 ? variables.map((v) => `{${v}}`).join("\n") : ""),
  );
  const [temperature, setTemperature] = useState(
    initial?.params.temperature != null ? String(initial.params.temperature) : "",
  );
  const [maxTokens, setMaxTokens] = useState(String(initial?.params.max_tokens ?? 2048));
  const [pickedScorer, setScorer] = useState<Scorer | null>(initial?.scorer ?? null);
  const [badAddress, setBadAddress] = useState(false);

  if (keys.isPending) return <Loading />;
  if (chosen === null) {
    return (
      <Empty>
        Add an OpenAI or Anthropic API key in{" "}
        <Link to="/settings" className="text-accent hover:underline">
          API keys
        </Link>{" "}
        before starting a run.
      </Empty>
    );
  }

  const isDocuMind = chosen === "documind";
  // DocuMind answers in sentences, so exact match would fail nearly everything.
  const scorers = isDocuMind ? SCORERS.filter((s) => s.id !== "llm_judge") : SCORERS;
  const scorer =
    scorers.find((s) => s.id === pickedScorer)?.id ?? (isDocuMind ? "contains" : "exact_match");
  const modelName = isDocuMind ? "DocuMind" : model || DEFAULT_MODEL[chosen];

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (chosen === null) return;
    const knowledgeBase = isDocuMind ? knowledgeBaseIn(model) : null;
    setBadAddress(isDocuMind && knowledgeBase === null);
    if (isDocuMind && knowledgeBase === null) return;
    start.mutate(
      {
        dataset_id: datasetId,
        version,
        name: name || `${modelName} on v${version}`,
        provider: chosen,
        model: knowledgeBase ?? modelName,
        prompt_template: template,
        temperature: chosen === "openai" && temperature !== "" ? Number(temperature) : null,
        max_tokens: Number(maxTokens),
        scorer,
      },
      { onSuccess: (run) => navigate(`/runs/${run.id}`) },
    );
  }

  return (
    <form onSubmit={handleSubmit} className="panel animate-rise space-y-5 p-5">
      <div className="flex items-center justify-between">
        <h2 className="font-medium">{initial ? "Run again" : "New run"}</h2>
        <span className="num text-[11px] text-mute">dataset v{version}</span>
      </div>

      <div className="grid gap-4 sm:grid-cols-[auto_1fr_1fr]">
        <div className="space-y-1.5">
          <span className="label-caps">provider</span>
          <div className="flex gap-1 rounded-md border border-line-strong bg-base p-1">
            {savedProviders.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => {
                  if (p !== chosen) setModel(""); // one provider's model means nothing to another
                  setProvider(p);
                }}
                className={`num rounded px-3 py-1 text-xs transition ${
                  p === chosen ? "bg-raised text-accent" : "text-mute hover:text-dim"
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>
        <label className="space-y-1.5">
          <span className="label-caps">{isDocuMind ? "knowledge base" : "model"}</span>
          <input
            value={model}
            onChange={(e) => {
              setModel(e.target.value);
              setBadAddress(false);
            }}
            placeholder={
              isDocuMind ? "paste its address from DocuMind" : DEFAULT_MODEL[chosen]
            }
            required={isDocuMind}
            className="field font-mono"
          />
          {isDocuMind && (
            <span className="block text-xs text-mute">
              Open the knowledge base in DocuMind and copy the address from your browser.
            </span>
          )}
        </label>
        <label className="space-y-1.5">
          <span className="label-caps">run name · optional</span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={`${modelName} on v${version}`}
            maxLength={100}
            className="field"
          />
        </label>
      </div>

      <label className="block space-y-1.5">
        <span className="label-caps">prompt template</span>
        <textarea
          value={template}
          onChange={(e) => setTemplate(e.target.value)}
          rows={5}
          required
          className="field font-mono text-xs leading-relaxed"
        />
        {variables.length > 0 && (
          <span className="block text-xs text-mute">
            Each item fills in:{" "}
            {variables.map((v) => (
              <code key={v} className="mr-1 font-mono text-accent">{`{${v}}`}</code>
            ))}
          </span>
        )}
      </label>

      <fieldset className="space-y-1.5">
        <legend className="label-caps mb-1.5">scorer</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {scorers.map((s) => (
            <label
              key={s.id}
              className={`cursor-pointer rounded-md border px-3 py-2.5 transition ${
                scorer === s.id ? "border-accent bg-accent/5" : "border-line-strong hover:border-mute"
              }`}
            >
              <input
                type="radio"
                name="scorer"
                value={s.id}
                checked={scorer === s.id}
                onChange={() => setScorer(s.id)}
                className="sr-only"
              />
              <span className={`num block text-xs ${scorer === s.id ? "text-accent" : "text-fg"}`}>
                {s.name}
              </span>
              <span className="block text-[11px] text-mute">{s.note}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-4 sm:grid-cols-4">
        {!isDocuMind && (
          <label className="space-y-1.5">
            <span className="label-caps">max tokens</span>
            <input
              type="number"
              min={1}
              max={8192}
              value={maxTokens}
              onChange={(e) => setMaxTokens(e.target.value)}
              required
              className="field num"
            />
          </label>
        )}
        {chosen === "openai" && (
          <label className="space-y-1.5">
            <span className="label-caps">temperature</span>
            <input
              type="number"
              min={0}
              max={2}
              step={0.1}
              placeholder="default"
              value={temperature}
              onChange={(e) => setTemperature(e.target.value)}
              className="field num"
            />
          </label>
        )}
      </div>

      {isDocuMind && (
        <p className="text-xs text-mute">
          DocuMind answers one question at a time, 10 to 60 seconds each on a computer without a
          graphics card. If the documents don't have the answer, the right result is{" "}
          <code className="font-mono text-accent">I don't know</code>, so use that as the expected
          value.
        </p>
      )}
      {badAddress && (
        <Alert>
          That isn't the address of a knowledge base. It looks like
          http://localhost:3000/…/…/ask, with two long ids.
        </Alert>
      )}
      {start.error && <Alert>{start.error.message}</Alert>}

      <div className="flex gap-2 border-t border-line pt-4">
        <Button type="submit" variant="primary" disabled={start.isPending}>
          {start.isPending ? "Starting…" : "Start run"}
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
