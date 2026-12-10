import { useEffect, useState } from "react";

type Health = "checking" | "ok" | "down";

const healthColour: Record<Health, string> = {
  checking: "text-slate-400",
  ok: "text-emerald-400",
  down: "text-rose-400",
};

export default function App() {
  const [health, setHealth] = useState<Health>("checking");

  useEffect(() => {
    fetch("/api/healthz")
      .then((response) => setHealth(response.ok ? "ok" : "down"))
      .catch(() => setHealth("down"));
  }, []);

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-100">
      <div className="space-y-4 text-center">
        <h1 className="text-5xl font-bold tracking-tight">EvalForge</h1>
        <p className="text-slate-400">Evaluate LLMs against your own datasets.</p>
        <p className="text-sm">
          API: <span className={healthColour[health]}>{health}</span>
        </p>
      </div>
    </main>
  );
}
