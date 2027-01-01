import { ArrowRight, Eye, EyeOff, GitBranch } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router";

import Logo from "../components/Logo";
import PipelineField from "../components/PipelineField";
import WakingNotice from "../components/WakingNotice";
import { Alert, Button } from "../components/ui";
import { useDemo, useLogin, useMe, useRegister } from "../lib/auth";

type Mode = "login" | "register";

const copy = {
  login: {
    title: "Log in",
    button: "Log in",
    prompt: "No account yet?",
    link: "/register",
    linkLabel: "Sign up",
  },
  register: {
    title: "Create an account",
    button: "Sign up",
    prompt: "Already have an account?",
    link: "/login",
    linkLabel: "Log in",
  },
} as const;

/** The real numbers from the demo account: same answers, three scorers. */
const SCORERS = [
  { name: "exact_match", score: 0, note: '"The capital is Paris." ≠ "Paris"' },
  { name: "contains", score: 100, note: "expected value found as a whole word" },
  { name: "llm_judge", score: 100, note: "a model grades it and says why" },
];

function Credits({ className }: { className: string }) {
  return (
    <p className={`num flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-mute ${className}`}>
      <span className="tracking-[0.08em] text-accent/80 uppercase">
        © {new Date().getFullYear()} · Bimbo Lawrence Damitan · MIT License
      </span>
      <span>FastAPI · Postgres job queue · React</span>
      <a
        href="https://github.com/Lawrenceabim/evalforge"
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-1 text-dim hover:text-accent"
      >
        <GitBranch className="size-3.5" /> source
      </a>
    </p>
  );
}

function Hero() {
  return (
    <section className="flex flex-col justify-between gap-8 p-6 pb-0 lg:gap-12 lg:p-14">
      <Logo />
      <div className="animate-rise max-w-xl space-y-5">
        <p className="label-caps text-accent!">LLM evaluation workbench</p>
        <h1 className="text-4xl leading-[1.1] font-semibold tracking-tight lg:text-5xl">
          Know the moment your prompt gets worse.
        </h1>
        <p className="text-dim">
          Version your test cases, run them against Claude or GPT with your own key, and score
          every answer by exact match, contains, or an LLM judge that explains its verdict.
        </p>
        <div className="panel relative hidden h-44 overflow-hidden lg:block">
          <PipelineField mode="hero" />
          <span className="label-caps absolute right-3 bottom-2">simulated · 72% pass</span>
        </div>
        <div className="panel hidden divide-y divide-line lg:block">
          <div className="flex items-center justify-between px-4 py-2">
            <span className="label-caps">same 5 answers · 3 scorers</span>
            <span className="label-caps">score</span>
          </div>
          {SCORERS.map((s) => (
            <div key={s.name} className="grid grid-cols-[7.5rem_1fr_3rem] items-center gap-4 px-4 py-2.5">
              <span className="num text-xs text-fg">{s.name}</span>
              <div className="space-y-1">
                <div className="h-1 overflow-hidden rounded-full bg-pending">
                  <div
                    className={s.score > 50 ? "h-full bg-pass" : "h-full bg-fail"}
                    style={{ width: `${Math.max(s.score, 3)}%` }}
                  />
                </div>
                <p className="text-[11px] text-mute">{s.note}</p>
              </div>
              <span className={`num text-right text-sm ${s.score > 50 ? "text-pass" : "text-fail"}`}>
                {s.score}%
              </span>
            </div>
          ))}
        </div>
      </div>
      <Credits className="hidden lg:flex" />
    </section>
  );
}

export default function AuthPage({ mode }: { mode: Mode }) {
  const me = useMe();
  const login = useLogin();
  const register = useRegister();
  const demo = useDemo();
  const mutation = mode === "login" ? login : register;
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const text = copy[mode];

  if (me.data) return <Navigate to="/" replace />;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    mutation.mutate({ email, password });
  }

  return (
    <main className="relative isolate grid min-h-screen lg:grid-cols-[1.2fr_1fr]">
      <PipelineField />
      <Hero />

      <section className="lg:border-l lg:border-line lg:bg-base/60">
        {/* One screen tall and sticky, so the form stays in view however long the left side is. */}
        <div className="flex items-center justify-center p-6 lg:sticky lg:top-0 lg:min-h-screen">
          <div className="animate-rise w-full max-w-sm space-y-6">
            {(me.isPending || demo.isPending) && <WakingNotice />}
            {mode === "login" && (
              <div className="panel space-y-3 p-5">
                <div className="flex items-center justify-between">
                  <span className="label-caps">no sign-up</span>
                  <span className="num text-[11px] text-pass">● read-only</span>
                </div>
                <p className="text-sm text-dim">
                  Browse real datasets, runs and judge verdicts in a shared demo account.
                </p>
                <Button
                  variant="primary"
                  className="w-full"
                  onClick={() => demo.mutate()}
                  disabled={demo.isPending}
                >
                  {demo.isPending ? "Opening the demo…" : "Try the demo"}
                  <ArrowRight className="size-4" />
                </Button>
                {demo.error && <Alert>{demo.error.message}</Alert>}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="flex items-baseline justify-between">
                <h2 className="text-lg font-semibold">{text.title}</h2>
                <p className="text-xs text-dim">
                  {text.prompt}{" "}
                  <Link to={text.link} className="text-accent hover:underline">
                    {text.linkLabel}
                  </Link>
                </p>
              </div>

              <label className="block space-y-1.5">
                <span className="label-caps">Email</span>
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="field"
                />
              </label>

              <label className="block space-y-1.5">
                <span className="label-caps">Password</span>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    minLength={mode === "register" ? 12 : undefined}
                    autoComplete={mode === "register" ? "new-password" : "current-password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="field pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((shown) => !shown)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    aria-pressed={showPassword}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-mute hover:text-fg"
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                {mode === "register" && (
                  <span className="text-xs text-mute">At least 12 characters.</span>
                )}
              </label>

              {mutation.error && <Alert>{mutation.error.message}</Alert>}

              <Button
                type="submit"
                variant={mode === "login" ? "outline" : "primary"}
                className="w-full"
                disabled={mutation.isPending}
              >
                {mutation.isPending ? "Please wait…" : text.button}
              </Button>
            </form>
            <Credits className="flex lg:hidden" />
          </div>
        </div>
      </section>
    </main>
  );
}
