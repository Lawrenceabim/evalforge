import { Play, Upload } from "lucide-react";
import { useRef, useState, type ChangeEvent } from "react";
import { useParams } from "react-router";

import StartRunForm from "../components/StartRunForm";
import { Alert, Button, Empty, Loading, PageHeader } from "../components/ui";
import { useMe } from "../lib/auth";
import { useDataset, useItems, useUploadVersion, useVersions } from "../lib/datasets";
import { preview } from "../lib/stats";

export default function DatasetPage() {
  const { datasetId = "" } = useParams();
  const me = useMe();
  const dataset = useDataset(datasetId);
  const versions = useVersions(datasetId);
  const upload = useUploadVersion(datasetId);
  const fileInput = useRef<HTMLInputElement>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const version = selected ?? versions.data?.[0]?.version;
  const items = useItems(datasetId, version);
  const [startingRun, setStartingRun] = useState(false);

  function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    upload.mutate(file, { onSuccess: (created) => setSelected(created.version) });
  }

  if (dataset.isPending) return <Loading />;
  if (dataset.isError) return <Alert>{dataset.error.message}</Alert>;

  const rows = items.data?.pages.flatMap((page) => page.items) ?? [];
  const variables = rows.length > 0 ? Object.keys(rows[0].input) : [];
  const current = versions.data?.find((v) => v.version === version);

  return (
    <>
      <PageHeader
        back={{ to: "/", label: "All datasets" }}
        eyebrow="dataset"
        title={<span className="font-mono">{dataset.data.name}</span>}
        description={dataset.data.description || undefined}
        actions={
          <>
            {!me.data?.read_only && (
              <Button size="sm" onClick={() => fileInput.current?.click()} disabled={upload.isPending}>
                <Upload className="size-3.5" />
                {upload.isPending ? "Uploading…" : "Upload JSONL"}
              </Button>
            )}
            {!me.data?.read_only && version !== undefined && rows.length > 0 && !startingRun && (
              <Button size="sm" variant="primary" onClick={() => setStartingRun(true)}>
                <Play className="size-3.5" /> Start run
              </Button>
            )}
            <input
              ref={fileInput}
              type="file"
              accept=".jsonl,application/jsonl"
              onChange={handleFile}
              className="hidden"
            />
          </>
        }
      />

      {versions.data && versions.data.length > 0 && (
        <div className="animate-rise flex flex-wrap items-center gap-4">
          <div className="flex flex-wrap gap-1 rounded-md border border-line bg-panel p-1">
            {versions.data.map((v) => (
              <button
                key={v.id}
                type="button"
                onClick={() => setSelected(v.version)}
                className={`num rounded px-2.5 py-1 text-xs transition ${
                  v.version === version ? "bg-raised text-accent" : "text-mute hover:text-dim"
                }`}
              >
                v{v.version}
              </button>
            ))}
          </div>
          {current && (
            <span className="num text-[11px] text-mute">
              {current.item_count} items · frozen {new Date(current.created_at).toLocaleString()}
            </span>
          )}
          {variables.length > 0 && (
            <span className="flex flex-wrap items-center gap-1.5">
              <span className="label-caps">variables</span>
              {variables.map((v) => (
                <code key={v} className="rounded bg-raised px-1.5 py-0.5 font-mono text-[11px] text-accent">
                  {`{${v}}`}
                </code>
              ))}
            </span>
          )}
        </div>
      )}

      {startingRun && version !== undefined && (
        <StartRunForm
          key={version}
          datasetId={datasetId}
          version={version}
          variables={variables}
          onCancel={() => setStartingRun(false)}
        />
      )}

      {upload.error && <Alert>{upload.error.message}</Alert>}

      {versions.data?.length === 0 && (
        <Empty>
          No versions yet. Upload a JSONL file with one test case per line, like{" "}
          <code className="font-mono text-xs text-accent">
            {'{"input": {"country": "France"}, "expected": "Paris"}'}
          </code>
        </Empty>
      )}

      {rows.length > 0 && (
        <section className="panel animate-rise overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="label-caps">
              <tr className="border-b border-line">
                <th className="px-4 py-2 font-normal">#</th>
                <th className="px-4 py-2 font-normal">input</th>
                <th className="px-4 py-2 font-normal">expected</th>
                <th className="px-4 py-2 font-normal">metadata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((item) => (
                <tr key={item.id} className="align-top transition hover:bg-raised/50">
                  <td className="num px-4 py-2.5 text-xs text-mute">{item.position + 1}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-dim">{preview(item.input)}</td>
                  <td className="px-4 py-2.5">{preview(item.expected)}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-mute">
                    {Object.keys(item.metadata).length > 0 ? preview(item.metadata) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {items.hasNextPage && (
        <Button size="sm" onClick={() => items.fetchNextPage()} disabled={items.isFetchingNextPage}>
          {items.isFetchingNextPage ? "Loading…" : "Load more"}
        </Button>
      )}
    </>
  );
}
