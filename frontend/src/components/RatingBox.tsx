import { Check, X } from "lucide-react";
import { useState } from "react";

import { useRateResult, type RunResult } from "../lib/runs";
import { Alert, Button } from "./ui";

const CHOICES = [
  { passed: true, label: "Pass", Icon: Check, on: "border-pass/60 bg-pass/10 text-pass" },
  { passed: false, label: "Fail", Icon: X, on: "border-fail/60 bg-fail/10 text-fail" },
];

/** Your own verdict on one answer. Give it a new `key` for every answer. */
export default function RatingBox({ runId, result }: { runId: string; result: RunResult }) {
  const rate = useRateResult(runId, result.position);
  const saved = result.human_note ?? "";
  const [note, setNote] = useState(saved);
  const rated = result.human_passed ?? null;

  return (
    <div className="space-y-2">
      <div className="label-caps">your verdict</div>
      <div className="flex flex-wrap items-center gap-2">
        {CHOICES.map(({ passed, label, Icon, on }) => (
          <button
            key={label}
            type="button"
            aria-pressed={rated === passed}
            disabled={rate.isPending}
            onClick={() => rate.mutate({ passed, note })}
            className={`inline-flex h-8 items-center gap-1.5 rounded-md border px-3 text-xs transition ${
              rated === passed ? on : "border-line-strong text-dim hover:border-mute hover:text-fg"
            }`}
          >
            <Icon className="size-3.5" /> {label}
          </button>
        ))}
        {rated !== null && (
          <Button
            size="sm"
            variant="ghost"
            disabled={rate.isPending}
            onClick={() => rate.mutate(null, { onSuccess: () => setNote("") })}
          >
            Clear
          </Button>
        )}
      </div>
      {rated !== null && (
        <div className="space-y-2">
          <textarea
            aria-label="Note"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Why? (optional)"
            rows={2}
            maxLength={2000}
            className="field text-xs"
          />
          {note.trim() !== saved && (
            <Button
              size="sm"
              disabled={rate.isPending}
              onClick={() => rate.mutate({ passed: rated, note })}
            >
              Save note
            </Button>
          )}
        </div>
      )}
      {rate.error && <Alert>{rate.error.message}</Alert>}
    </div>
  );
}
