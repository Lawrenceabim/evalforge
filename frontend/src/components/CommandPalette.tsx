import { Activity, Database, KeyRound, LogOut, Search, type LucideIcon } from "lucide-react";
import { useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router";

import { useLogout } from "../lib/auth";
import { useDatasets } from "../lib/datasets";
import { modelLabel, useRuns } from "../lib/runs";
import { Kbd } from "./ui";

type Command = { id: string; label: string; hint: string; icon: LucideIcon; run: () => void };

/** Ctrl+K: jump to any page, dataset or run by typing part of its name. */
export default function CommandPalette({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const logout = useLogout();
  const datasets = useDatasets();
  const runs = useRuns();
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);

  const go = (to: string) => () => navigate(to);
  const commands: Command[] = [
    { id: "nav-datasets", label: "Datasets", hint: "page", icon: Database, run: go("/") },
    { id: "nav-runs", label: "Runs", hint: "page", icon: Activity, run: go("/runs") },
    { id: "nav-settings", label: "Settings · API keys", hint: "page", icon: KeyRound, run: go("/settings") },
    ...(datasets.data ?? []).map((d) => ({
      id: `d-${d.id}`,
      label: d.name,
      hint: "dataset",
      icon: Database,
      run: go(`/datasets/${d.id}`),
    })),
    ...(runs.data ?? []).map((r) => ({
      id: `r-${r.id}`,
      label: r.name,
      hint: `run · ${modelLabel(r)}`,
      icon: Activity,
      run: go(`/runs/${r.id}`),
    })),
    { id: "logout", label: "Log out", hint: "action", icon: LogOut, run: () => logout.mutate() },
  ];

  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = commands
    .filter((c) => words.every((w) => `${c.label} ${c.hint}`.toLowerCase().includes(w)))
    .slice(0, 12);
  const selected = Math.min(active, Math.max(matches.length - 1, 0));

  function choose(command: Command | undefined) {
    if (!command) return;
    onClose();
    command.run();
  }

  function handleKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((selected + 1) % Math.max(matches.length, 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((selected - 1 + matches.length) % Math.max(matches.length, 1));
    } else if (event.key === "Enter") {
      choose(matches[selected]);
    } else if (event.key === "Escape") {
      onClose();
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-base/70 px-4 pt-[15vh] backdrop-blur-sm"
      onMouseDown={onClose}
    >
      <div
        role="dialog"
        aria-label="Command palette"
        className="animate-rise w-full max-w-lg overflow-hidden rounded-lg border border-line-strong bg-panel shadow-2xl shadow-black/60"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 border-b border-line px-4">
          <Search className="size-4 text-mute" />
          <input
            autoFocus
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
            }}
            onKeyDown={handleKey}
            placeholder="Jump to a page, dataset or run…"
            className="h-12 flex-1 bg-transparent text-sm outline-none placeholder:text-mute"
          />
          <Kbd>esc</Kbd>
        </div>
        <ul className="max-h-80 overflow-y-auto p-1.5">
          {matches.length === 0 && <li className="px-3 py-6 text-center text-sm text-mute">No matches</li>}
          {matches.map((c, i) => (
            <li key={c.id}>
              <button
                type="button"
                onMouseEnter={() => setActive(i)}
                onClick={() => choose(c)}
                className={`flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm ${
                  i === selected ? "bg-raised text-fg" : "text-dim"
                }`}
              >
                <c.icon className={`size-4 ${i === selected ? "text-accent" : "text-mute"}`} />
                <span className="flex-1 truncate">{c.label}</span>
                <span className="num text-[11px] text-mute">{c.hint}</span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
