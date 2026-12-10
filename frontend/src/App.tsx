import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router";

import { useMe } from "./lib/auth";
import AuthPage from "./pages/AuthPage";
import HomePage from "./pages/HomePage";

function FullScreenMessage({ text }: { text: string }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-400">
      {text}
    </main>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const me = useMe();
  if (me.isPending) return <FullScreenMessage text="Loading…" />;
  if (me.isError) return <FullScreenMessage text="Can't reach the API. Is the backend running?" />;
  if (!me.data) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage key="login" mode="login" />} />
      <Route path="/register" element={<AuthPage key="register" mode="register" />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <HomePage />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
