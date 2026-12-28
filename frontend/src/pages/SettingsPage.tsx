import { useState, type FormEvent } from "react";

import { Alert, Button, Loading, PageHeader } from "../components/ui";
import {
  useAvailableProviders,
  useDeleteProviderKey,
  useProviderKeys,
  useSaveProviderKey,
  type Provider,
  type ProviderKey,
} from "../lib/providerKeys";

type ProviderInfo = { id: Provider; name: string; placeholder: string; keysUrl?: string };

const PROVIDERS: ProviderInfo[] = [
  {
    id: "anthropic",
    name: "Anthropic",
    placeholder: "sk-ant-...",
    keysUrl: "https://console.anthropic.com/settings/keys",
  },
  {
    id: "openai",
    name: "OpenAI",
    placeholder: "sk-...",
    keysUrl: "https://platform.openai.com/api-keys",
  },
  { id: "documind", name: "DocuMind", placeholder: "documind_..." },
];

/** How a key travels: sealed with a public key on the way in, opened only by the worker. */
const FLOW = [
  { step: "browser", note: "you paste it once" },
  { step: "api", note: "seals with public key" },
  { step: "postgres", note: "stores ciphertext" },
  { step: "worker", note: "opens with private key" },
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
    <section className="panel animate-rise space-y-4 p-4">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className={`size-2 rounded-full ${saved ? "bg-pass" : "bg-line-strong"}`} />
          <h2 className="font-medium">{provider.name}</h2>
          <span className="num text-[11px] text-mute">
            {saved ? `sealed · …${saved.last_four}` : "no key"}
          </span>
        </div>
        {saved && (
          <Button size="sm" variant="ghost" onClick={() => remove.mutate(saved.id)} disabled={remove.isPending}>
            Remove
          </Button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="password"
          required
          minLength={8}
          autoComplete="off"
          aria-label={`${provider.name} API key`}
          placeholder={saved ? "Paste a new key to replace it" : provider.placeholder}
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          className="field flex-1 font-mono"
        />
        <Button type="submit" variant="primary" disabled={save.isPending}>
          {save.isPending ? "Sealing…" : "Save"}
        </Button>
      </form>

      {error && <Alert>{error.message}</Alert>}

      {provider.keysUrl ? (
        <a
          href={provider.keysUrl}
          target="_blank"
          rel="noreferrer"
          className="inline-block text-xs text-dim hover:text-accent"
        >
          Get an {provider.name} API key ↗
        </a>
      ) : (
        <p className="text-xs text-mute">
          In DocuMind, open "API keys and usage" and create a key with read access.
        </p>
      )}
    </section>
  );
}

export default function SettingsPage() {
  const keys = useProviderKeys();
  const available = useAvailableProviders();

  return (
    <>
      <PageHeader
        eyebrow="settings"
        title="API keys"
        description="Bring your own key. It's encrypted before it's stored, never shown again, and only the worker can decrypt it."
      />

      <div className="panel animate-rise overflow-x-auto p-4">
        <div className="flex min-w-max items-center gap-2">
          {FLOW.map((f, i) => (
            <div key={f.step} className="flex items-center gap-2">
              <div className="rounded-md border border-line bg-base px-3 py-2">
                <p className="num text-xs text-fg">{f.step}</p>
                <p className="text-[11px] text-mute">{f.note}</p>
              </div>
              {i < FLOW.length - 1 && <span className="num text-mute">──▶</span>}
            </div>
          ))}
        </div>
      </div>

      {keys.isPending && <Loading />}
      {keys.isError && <Alert>{keys.error.message}</Alert>}
      {keys.data && (
        <div className="grid gap-4 lg:grid-cols-2">
          {PROVIDERS.filter((p) => available.includes(p.id)).map((provider) => (
            <ProviderCard
              key={provider.id}
              provider={provider}
              saved={keys.data.find((k) => k.provider === provider.id)}
            />
          ))}
        </div>
      )}
    </>
  );
}
