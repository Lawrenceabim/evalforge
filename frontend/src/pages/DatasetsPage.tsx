import { useState, type FormEvent } from "react";
import { Link } from "react-router";

import { useCreateDataset, useDatasets } from "../lib/datasets";

const inputClass =
  "w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 outline-none focus:border-indigo-500";

export default function DatasetsPage() {
  const datasets = useDatasets();
  const create = useCreateDataset();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    create.mutate(
      { name, description },
      {
        onSuccess: () => {
          setName("");
          setDescription("");
        },
      },
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold">Datasets</h1>
        <p className="mt-1 text-slate-400">
          Test cases to run models against. Every upload becomes a new, frozen version.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="grid gap-3 rounded-2xl border border-slate-800 bg-slate-900 p-5 sm:grid-cols-[1fr_2fr_auto]"
      >
        <input
          required
          maxLength={100}
          placeholder="Name, e.g. world-capitals"
          aria-label="Dataset name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className={inputClass}
        />
        <input
          maxLength={2000}
          placeholder="Description (optional)"
          aria-label="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className={inputClass}
        />
        <button
          type="submit"
          disabled={create.isPending}
          className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold hover:bg-indigo-500 disabled:opacity-50"
        >
          Create
        </button>
        {create.error && (
          <p role="alert" className="text-sm text-rose-300 sm:col-span-3">
            {create.error.message}
          </p>
        )}
      </form>

      {datasets.isPending && <p className="text-slate-400">Loading…</p>}
      {datasets.isError && <p className="text-rose-300">{datasets.error.message}</p>}

      {datasets.data?.length === 0 && (
        <p className="rounded-2xl border border-dashed border-slate-800 p-10 text-center text-slate-400">
          No datasets yet. Create your first one above.
        </p>
      )}

      {datasets.data && datasets.data.length > 0 && (
        <ul className="divide-y divide-slate-800 rounded-2xl border border-slate-800">
          {datasets.data.map((dataset) => (
            <li key={dataset.id}>
              <Link
                to={`/datasets/${dataset.id}`}
                className="flex items-center justify-between px-5 py-4 hover:bg-slate-900"
              >
                <div>
                  <p className="font-semibold">{dataset.name}</p>
                  {dataset.description && (
                    <p className="text-sm text-slate-400">{dataset.description}</p>
                  )}
                </div>
                <span className="text-sm text-slate-500">
                  {new Date(dataset.created_at).toLocaleDateString()}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
