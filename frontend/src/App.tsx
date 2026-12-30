import type { ReactNode } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router";

import AppLayout from "./components/AppLayout";
import WakingNotice from "./components/WakingNotice";
import { Button } from "./components/ui";
import { useMe } from "./lib/auth";
import AuthPage from "./pages/AuthPage";
import ComparePage from "./pages/ComparePage";
import DatasetPage from "./pages/DatasetPage";
import DatasetsPage from "./pages/DatasetsPage";
import RunPage from "./pages/RunPage";
import RunsPage from "./pages/RunsPage";
import SettingsPage from "./pages/SettingsPage";

function FullScreen({ children }: { children: ReactNode }) {
  return (
    <main className="num flex min-h-screen flex-col items-center justify-center gap-5 p-6 text-xs text-dim">
      {children}
    </main>
  );
}

function RequireAuth() {
  const me = useMe();
  if (me.isPending) {
    return (
      <FullScreen>
        <span>
          Loading…<span className="animate-blink">_</span>
        </span>
        <WakingNotice />
      </FullScreen>
    );
  }
  if (me.isError) {
    return (
      <FullScreen>
        <span>Can't reach the server.</span>
        <Button size="sm" onClick={() => window.location.reload()}>
          Try again
        </Button>
      </FullScreen>
    );
  }
  if (!me.data) return <Navigate to="/login" replace />;
  return <Outlet />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage key="login" mode="login" />} />
      <Route path="/register" element={<AuthPage key="register" mode="register" />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<DatasetsPage />} />
          <Route path="datasets/:datasetId" element={<DatasetPage />} />
          <Route path="runs" element={<RunsPage />} />
          <Route path="runs/:runId" element={<RunPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
