import { Activity, Database, KeyRound, LogOut, Search, type LucideIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router";

import { useLogout, useMe } from "../lib/auth";
import CommandPalette from "./CommandPalette";
import Logo from "./Logo";
import PipelineField from "./PipelineField";
import { Kbd } from "./ui";

const NAV: { to: string; label: string; icon: LucideIcon; key: string; end?: boolean }[] = [
  { to: "/", label: "Datasets", icon: Database, key: "d", end: true },
  { to: "/runs", label: "Runs", icon: Activity, key: "r" },
  { to: "/settings", label: "API keys", icon: KeyRound, key: "s" },
];

/** True while the user is typing somewhere, so single-key shortcuts stay out of the way. */
function isTyping(target: EventTarget | null) {
  const el = target as HTMLElement | null;
  return !!el && (el.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName));
}

function navClass({ isActive }: { isActive: boolean }) {
  return `group flex items-center gap-3 rounded-md px-2.5 py-1.5 text-sm transition ${
    isActive ? "bg-raised text-fg" : "text-dim hover:bg-raised/60 hover:text-fg"
  }`;
}

export default function AppLayout() {
  const me = useMe();
  const logout = useLogout();
  const navigate = useNavigate();
  const [palette, setPalette] = useState(false);
  const pendingG = useRef(0);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPalette((open) => !open);
        return;
      }
      if (isTyping(event.target) || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key === "/") {
        event.preventDefault();
        setPalette(true);
        return;
      }
      // Two-key jumps: g then d / r / s.
      if (event.key === "g") {
        pendingG.current = event.timeStamp;
        return;
      }
      if (event.timeStamp - pendingG.current < 1000) {
        const target = NAV.find((n) => n.key === event.key);
        pendingG.current = 0;
        if (target) navigate(target.to);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigate]);

  const readOnly = me.data?.read_only;
  const signUp = () => logout.mutate(undefined, { onSuccess: () => navigate("/register") });

  return (
    <div className="relative isolate min-h-screen md:grid md:grid-cols-[14rem_1fr]">
      <PipelineField />

      <aside className="flex items-center justify-between gap-4 border-b border-line bg-base/80 px-4 py-3 backdrop-blur md:sticky md:top-0 md:h-screen md:flex-col md:items-stretch md:justify-start md:border-r md:border-b-0 md:px-3 md:py-5">
        <Link to="/" className="md:px-2.5">
          <Logo />
        </Link>

        <button
          type="button"
          onClick={() => setPalette(true)}
          className="hidden items-center gap-2 rounded-md border border-line bg-panel px-2.5 py-1.5 text-xs text-mute transition hover:border-line-strong hover:text-dim md:mt-6 md:flex"
        >
          <Search className="size-3.5" />
          <span className="flex-1 text-left">Jump to…</span>
          <Kbd>Ctrl K</Kbd>
        </button>

        <nav className="flex gap-1 md:mt-4 md:flex-col">
          <span className="label-caps hidden px-2.5 pb-1 md:block">workspace</span>
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={navClass}>
              <item.icon className="size-4 shrink-0" />
              <span className="hidden sm:inline md:flex-1">{item.label}</span>
              <span className="num hidden text-[10px] text-mute opacity-0 transition group-hover:opacity-100 md:inline">
                g {item.key}
              </span>
            </NavLink>
          ))}
        </nav>

        <button
          type="button"
          onClick={() => logout.mutate()}
          aria-label="Log out"
          className="text-mute hover:text-fail md:hidden"
        >
          <LogOut className="size-4" />
        </button>

        <div className="hidden space-y-3 md:mt-auto md:block">
          {readOnly && (
            <div className="rounded-md border border-accent/30 bg-accent/5 p-3 text-xs text-dim">
              <p className="num mb-1 text-[11px] tracking-wide text-accent uppercase">
                ● demo · read-only
              </p>
              Look around freely. To run your own evals,{" "}
              <button
                type="button"
                onClick={signUp}
                className="text-accent underline-offset-2 hover:underline"
              >
                sign up
              </button>
              .
            </div>
          )}
          <div className="flex items-center gap-2 border-t border-line px-2.5 pt-3">
            <span className="size-1.5 rounded-full bg-pass" title="API connected" />
            <span className="num flex-1 truncate text-[11px] text-dim">{me.data?.email}</span>
            <button
              type="button"
              onClick={() => logout.mutate()}
              aria-label="Log out"
              title="Log out"
              className="text-mute transition hover:text-fail"
            >
              <LogOut className="size-4" />
            </button>
          </div>
          <a
            href="https://github.com/Lawrenceabim/evalforge"
            target="_blank"
            rel="noreferrer"
            className="num block px-2.5 text-[10px] tracking-[0.08em] text-accent/70 uppercase hover:text-accent"
          >
            © {new Date().getFullYear()} · Bimbo Lawrence Damitan
          </a>
        </div>
      </aside>

      <div className="min-w-0">
        {readOnly && (
          <div className="border-b border-accent/30 bg-accent/5 px-4 py-2 text-center text-xs text-accent md:hidden">
            Read-only demo.{" "}
            <button type="button" onClick={signUp} className="underline">
              Sign up
            </button>{" "}
            to run your own evals.
          </div>
        )}
        <main className="mx-auto max-w-6xl space-y-8 px-4 py-8 md:px-10">
          <Outlet />
        </main>
      </div>

      {palette && <CommandPalette onClose={() => setPalette(false)} />}
    </div>
  );
}
