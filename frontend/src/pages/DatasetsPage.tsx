import { Database, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";

import { Alert, Button, Empty, Loading, PageHeader } from "../components/ui";
import { useMe } from "../lib/auth";
import { useCreateDataset, useDatasets } from "../lib/datasets";
import { relativeTime } from "../lib/stats";

export default function DatasetsPage() {
  const me = useMe();
  const datasets = useDatasets();
  const create = useCreateDataset();
  const [open, setOpen] = useState(false);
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
          setOpen(false);
        },
      },
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="workspace"
        title="Datasets"
        description="Test cases to run models against. Every upload becomes a new, frozen version, so a run can always be reproduced."
        actions={
          !open &&
          !me.data?.read_only && (
            <Button variant="primary" size="sm" onClick={() => setOpen(true)}>
              <Plus className="size-3.5" /> New dataset
            </Button>
          )
        }
      />

      {open && (
        <form
          onSubmit={handleSubmit}
          className="panel animate-rise grid gap-3 p-4 sm:grid-cols-[1fr_2fr_auto_auto]"
        >
          <input
            autoFocus
            required
            maxLength={100}
            placeholder="name, e.g. world-capitals"
            aria-label="Dataset name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="field font-mono"
          />
          <input
            maxLength={2000}
            placeholder="Description (optional)"
            aria-label="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="field"
          />
          <Button type="submit" variant="primary" disabled={create.isPending}>
            Create
          </Button>
          <Button variant="ghost" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          {create.error && (
            <div className="sm:col-span-4">
              <Alert>{create.error.message}</Alert>
            </div>
          )}
        </form>
      )}

      {datasets.isPending && <Loading />}
      {datasets.isError && <Alert>{datasets.error.message}</Alert>}

      {datasets.data?.length === 0 && (
        <Empty>No datasets yet. Create one, then upload a JSONL file of test cases.</Empty>
      )}

      {datasets.data && datasets.data.length > 0 && (
        <section className="panel animate-rise overflow-hidden">
          <div className="label-caps grid grid-cols-[1fr_8rem] gap-4 border-b border-line px-4 py-2">
            <span>name</span>
            <span className="text-right">created</span>
          </div>
          <ul className="divide-y divide-line">
            {datasets.data.map((dataset) => (
              <li key={dataset.id}>
                <Link
                  to={`/datasets/${dataset.id}`}
                  className="group grid grid-cols-[1fr_8rem] items-center gap-4 px-4 py-3 transition hover:bg-raised/50"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <Database className="size-4 shrink-0 text-mute group-hover:text-accent" />
                    <div className="min-w-0">
                      <p className="num truncate text-sm text-fg">{dataset.name}</p>
                      {dataset.description && (
                        <p className="truncate text-xs text-dim">{dataset.description}</p>
                      )}
                    </div>
                  </div>
                  <span className="num text-right text-[11px] text-mute">
                    {relativeTime(dataset.created_at)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
