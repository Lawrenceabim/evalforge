import { useRef, useState, type ChangeEvent } from "react";
import { Link, useParams } from "react-router";

import StartRunForm from "../components/StartRunForm";
import { useDataset, useItems, useUploadVersion, useVersions } from "../lib/datasets";

function preview(value: unknown): string {
  if (value === null || value === undefined) return "—";
  return typeof value === "string" ? value : JSON.stringify(value);
}

export default function DatasetPage() {
  const { datasetId = "" } = useParams();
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

  if (dataset.isPending) return <p className="text-slate-400">Loading…</p>;
  if (dataset.isError) return <p className="text-rose-300">{dataset.error.message}</p>;

  const rows = items.data?.pages.flatMap((page) => page.items) ?? [];
  const variables = rows.length > 0 ? Object.keys(rows[0].input) : [];

  return (
    <div className="space-y-6">
      <div>
        <Link to="/" className="text-sm text-indigo-400 hover:underline">
          ← All datasets
        </Link>
        <h1 className="mt-2 text-2xl font-bold">{dataset.data.name}</h1>
        {dataset.data.description && (
          <p className="mt-1 text-slate-400">{dataset.data.description}</p>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        {versions.data && versions.data.length > 0 && (
          <select
            aria-label="Version"
            value={version}
            onChange={(e) => setSelected(Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
          >
            {versions.data.map((v) => (
              <option key={v.id} value={v.version}>
                v{v.version} · {v.item_count} items
              </option>
            ))}
          </select>
        )}
        <button
          type="button"
          onClick={() => fileInput.current?.click()}
          disabled={upload.isPending}
          className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold hover:bg-indigo-500 disabled:opacity-50"
        >
          {upload.isPending ? "Uploading…" : "Upload JSONL"}
        </button>
        {version !== undefined && rows.length > 0 && !startingRun && (
          <button
            type="button"
            onClick={() => setStartingRun(true)}
            className="rounded-lg border border-indigo-500 px-4 py-2 font-semibold text-indigo-300 hover:bg-indigo-950"
          >
            Start run
          </button>
        )}
        <input
          ref={fileInput}
          type="file"
          accept=".jsonl,application/jsonl"
          onChange={handleFile}
          className="hidden"
        />
      </div>

      {startingRun && version !== undefined && (
        <StartRunForm
          key={version}
          datasetId={datasetId}
          version={version}
          variables={variables}
          onCancel={() => setStartingRun(false)}
        />
      )}

      {upload.error && (
        <p role="alert" className="rounded-lg bg-rose-950 px-3 py-2 text-sm text-rose-300">
          {upload.error.message}
        </p>
      )}

      {versions.data?.length === 0 && (
        <p className="rounded-2xl border border-dashed border-slate-800 p-10 text-center text-slate-400">
          No versions yet. Upload a JSONL file with one test case per line.
        </p>
      )}

      {rows.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-slate-800">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">#</th>
                <th className="px-4 py-3 font-medium">Input</th>
                <th className="px-4 py-3 font-medium">Expected</th>
                <th className="px-4 py-3 font-medium">Metadata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {rows.map((item) => (
                <tr key={item.id} className="align-top">
                  <td className="px-4 py-3 text-slate-500">{item.position + 1}</td>
                  <td className="px-4 py-3 font-mono text-xs">{preview(item.input)}</td>
                  <td className="px-4 py-3">{preview(item.expected)}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-400">
                    {Object.keys(item.metadata).length > 0 ? preview(item.metadata) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {items.hasNextPage && (
        <button
          type="button"
          onClick={() => items.fetchNextPage()}
          disabled={items.isFetchingNextPage}
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800"
        >
          {items.isFetchingNextPage ? "Loading…" : "Load more"}
        </button>
      )}
    </div>
  );
}
