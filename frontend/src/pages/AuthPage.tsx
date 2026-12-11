import { Eye, EyeOff } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router";

import { useDemo, useLogin, useMe, useRegister } from "../lib/auth";

type Mode = "login" | "register";

const copy = {
  login: {
    title: "Welcome back",
    button: "Log in",
    prompt: "No account yet?",
    link: "/register",
    linkLabel: "Sign up",
  },
  register: {
    title: "Create your account",
    button: "Sign up",
    prompt: "Already have an account?",
    link: "/login",
    linkLabel: "Log in",
  },
} as const;

const inputClass =
  "w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 outline-none focus:border-indigo-500";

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
    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 text-slate-100">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm space-y-5 rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-xl"
      >
        <div>
          <p className="text-sm font-semibold text-indigo-400">EvalForge</p>
          <h1 className="mt-1 text-2xl font-bold">{text.title}</h1>
        </div>

        <label className="block space-y-1">
          <span className="text-sm text-slate-300">Email</span>
          <input
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className={inputClass}
          />
        </label>

        <label className="block space-y-1">
          <span className="text-sm text-slate-300">Password</span>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              required
              minLength={mode === "register" ? 12 : undefined}
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={`${inputClass} pr-10`}
            />
            <button
              type="button"
              onClick={() => setShowPassword((shown) => !shown)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-200"
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
          {mode === "register" && (
            <span className="text-xs text-slate-500">At least 12 characters.</span>
          )}
        </label>

        {mutation.error && (
          <p role="alert" className="rounded-lg bg-rose-950 px-3 py-2 text-sm text-rose-300">
            {mutation.error.message}
          </p>
        )}

        <button
          type="submit"
          disabled={mutation.isPending}
          className="w-full rounded-lg bg-indigo-600 py-2 font-semibold hover:bg-indigo-500 disabled:opacity-50"
        >
          {mutation.isPending ? "Please wait…" : text.button}
        </button>

        <p className="text-center text-sm text-slate-400">
          {text.prompt}{" "}
          <Link to={text.link} className="text-indigo-400 hover:underline">
            {text.linkLabel}
          </Link>
        </p>

        {mode === "login" && (
          <div className="space-y-2 border-t border-slate-800 pt-5">
            <button
              type="button"
              onClick={() => demo.mutate()}
              disabled={demo.isPending}
              className="w-full rounded-lg border border-slate-700 py-2 font-semibold hover:bg-slate-800 disabled:opacity-50"
            >
              {demo.isPending ? "Opening the demo…" : "Try the demo"}
            </button>
            <p className="text-center text-xs text-slate-500">
              Read-only: browse real runs and scores without signing up.
            </p>
            {demo.error && (
              <p role="alert" className="text-center text-sm text-rose-300">
                {demo.error.message}
              </p>
            )}
          </div>
        )}
      </form>
    </main>
  );
}
