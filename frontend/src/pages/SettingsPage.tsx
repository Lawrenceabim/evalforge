import { useState, type FormEvent } from "react";

import {
  useDeleteProviderKey,
  useProviderKeys,
  useSaveProviderKey,
  type Provider,
  type ProviderKey,
} from "../lib/providerKeys";

type ProviderInfo = { id: Provider; name: string; placeholder: string; keysUrl: string };

const PROVIDERS: ProviderInfo[] = [
  {
    id: "openai",
    name: "OpenAI",
    placeholder: "sk-...",
    keysUrl: "https://platform.openai.com/api-keys",
  },
  {
    id: "anthropic",
    name: "Anthropic",
    placeholder: "sk-ant-...",
    keysUrl: "https://console.anthropic.com/settings/keys",
  },
];

function ProviderCard({ provider, saved }: { provider: ProviderInfo; saved?: ProviderKey }) {
  const save = useSaveProviderKey();
  const remove = useDeleteProviderKey();
  const [apiKey, setApiKey] = useState("");
  const error = save.error ?? remove.error;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate({ provider: provider.id, api_key: apiKey }, { onSuccess: () => setApiKey("") });
  }

  return (
    <section className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="font-semibold">{provider.name}</h2>
          <p className="text-sm text-slate-400">
            {saved ? `Saved key ending in …${saved.last_four}` : "No key saved yet"}
          </p>
        </div>
        {saved && (
          <button
            type="button"
            onClick={() => remove.mutate(saved.id)}
            disabled={remove.isPending}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800 disabled:opacity-50"
          >
            Remove
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          type="password"
          required
          minLength={8}
          autoComplete="off"
          aria-label={`${provider.name} API key`}
          placeholder={saved ? "Paste a new key to replace it" : provider.placeholder}
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-sm outline-none focus:border-indigo-500"
        />
        <button
          type="submit"
          disabled={save.isPending}
          className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold hover:bg-indigo-500 disabled:opacity-50"
        >
          {save.isPending ? "Saving…" : "Save"}
        </button>
      </form>

      {error && (
        <p role="alert" className="rounded-lg bg-rose-950 px-3 py-2 text-sm text-rose-300">
          {error.message}
        </p>
      )}

      <a
        href={provider.keysUrl}
        target="_blank"
        rel="noreferrer"
        className="inline-block text-sm text-indigo-400 hover:underline"
      >
        Get an {provider.name} API key ↗
      </a>
    </section>
  );
}

export default function SettingsPage() {
  const keys = useProviderKeys();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="mt-1 text-slate-400">
          Your model provider keys. They are encrypted before they are stored, are never shown
          again, and are only used to run your evals.
        </p>
      </div>

      {keys.isPending && <p className="text-slate-400">Loading…</p>}
      {keys.isError && <p className="text-rose-300">{keys.error.message}</p>}
      {keys.data &&
        PROVIDERS.map((provider) => (
          <ProviderCard
            key={provider.id}
            provider={provider}
            saved={keys.data.find((k) => k.provider === provider.id)}
          />
        ))}
    </div>
  );
}
