import { Link, NavLink, Outlet, useNavigate } from "react-router";

import { useLogout, useMe } from "../lib/auth";

function navClass({ isActive }: { isActive: boolean }) {
  return isActive ? "text-slate-100" : "text-slate-400 hover:text-slate-200";
}

export default function AppLayout() {
  const me = useMe();
  const logout = useLogout();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
        <div className="flex items-center gap-8">
          <Link to="/" className="font-bold">
            EvalForge
          </Link>
          <nav className="flex gap-5 text-sm">
            <NavLink to="/" end className={navClass}>
              Datasets
            </NavLink>
            <NavLink to="/runs" className={navClass}>
              Runs
            </NavLink>
            <NavLink to="/settings" className={navClass}>
              Settings
            </NavLink>
          </nav>
        </div>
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
      {me.data?.read_only && (
        <div className="border-b border-amber-900 bg-amber-950/40 px-6 py-2 text-center text-sm text-amber-200">
          You're viewing a read-only demo. Browse the datasets, runs and comparisons.{" "}
          <button
            type="button"
            onClick={() => logout.mutate(undefined, { onSuccess: () => navigate("/register") })}
            className="font-semibold underline hover:text-amber-100"
          >
            Sign up
          </button>{" "}
          to run your own evals.
        </div>
      )}
      <main className="mx-auto max-w-5xl p-6">
        <Outlet />
      </main>
    </div>
  );
}
