import { Link, Outlet } from "react-router";

import { useLogout, useMe } from "../lib/auth";

export default function AppLayout() {
  const me = useMe();
  const logout = useLogout();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
        <Link to="/" className="font-bold">
          EvalForge
        </Link>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-slate-400">{me.data?.email}</span>
          <button
            type="button"
            onClick={() => logout.mutate()}
            className="rounded-lg border border-slate-700 px-3 py-1.5 hover:bg-slate-800"
          >
            Log out
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl p-6">
        <Outlet />
      </main>
    </div>
  );
}
