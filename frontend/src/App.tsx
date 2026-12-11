import { Navigate, Outlet, Route, Routes } from "react-router";

import AppLayout from "./components/AppLayout";
import { useMe } from "./lib/auth";
import AuthPage from "./pages/AuthPage";
import ComparePage from "./pages/ComparePage";
import DatasetPage from "./pages/DatasetPage";
import DatasetsPage from "./pages/DatasetsPage";
import RunPage from "./pages/RunPage";
import RunsPage from "./pages/RunsPage";
import SettingsPage from "./pages/SettingsPage";

function FullScreenMessage({ text }: { text: string }) {
  return (
    <main className="num flex min-h-screen items-center justify-center text-xs text-dim">
      {text}
      <span className="animate-blink">_</span>
    </main>
  );
}

function RequireAuth() {
  const me = useMe();
  if (me.isPending) return <FullScreenMessage text="Loading…" />;
  if (me.isError) return <FullScreenMessage text="Can't reach the API. Is the backend running?" />;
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
