import { useLogout, useMe } from "../lib/auth";

export default function HomePage() {
  const me = useMe();
  const logout = useLogout();

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <header className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
        <span className="font-bold">EvalForge</span>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-slate-400">{me.data?.email}</span>
          <button
            onClick={() => logout.mutate()}
            className="rounded-lg border border-slate-700 px-3 py-1.5 hover:bg-slate-800"
          >
            Log out
          </button>
        </div>
      </header>
      <section className="p-6">
        <h1 className="text-2xl font-bold">Datasets</h1>
        <p className="mt-2 text-slate-400">Coming next: upload and browse your evaluation datasets.</p>
      </section>
    </main>
  );
}
