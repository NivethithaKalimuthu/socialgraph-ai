import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ErrorBox, Loading } from "./components/ui";
import { WorkspaceContext } from "./hooks/useWorkspace";
import { Shell } from "./layouts/Shell";
import { AccountDetailPage } from "./pages/AccountDetail";
import { Accounts } from "./pages/Accounts";
import { Alerts } from "./pages/Alerts";
import { Dashboard } from "./pages/Dashboard";
import { Datasets } from "./pages/Datasets";
import { GraphExplorer } from "./pages/GraphExplorer";
import { Groups } from "./pages/Groups";
import { Hunting } from "./pages/Hunting";
import { Login } from "./pages/Login";
import { Models } from "./pages/Models";
import { Reports } from "./pages/Reports";
import { Scanner } from "./pages/Scanner";
import { Settings } from "./pages/Settings";
import { api, getToken, setToken } from "./services/api";
import type { Analysis, User } from "./types";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(!getToken());
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (getToken()) api.get<User>("/auth/me").then(setUser).catch((e: Error) => setError(e.message)).finally(() => setReady(true));
  }, []);
  const refresh = useCallback(async () => {
    const list = await api.get<Analysis[]>("/analyses");
    setAnalyses(list); setSelected(null);
  }, []);
  useEffect(() => { if (user) refresh().catch((e: Error) => setError(e.message)); }, [user, refresh]);

  if (!ready) return <Loading />;
  if (!user) return <><Login onLogin={(token, u) => { setError(""); setToken(token); setUser(u); }} />{error && <ErrorBox message={error} />}</>;
  const analysis = analyses.find((a) => a.id === selected) ?? analyses[0] ?? null;
  const logout = () => { setToken(""); setUser(null); setAnalyses([]); };

  return (
    <WorkspaceContext.Provider value={{ user, analyses, analysis, select: setSelected, refresh, logout }}>
      <BrowserRouter>
        <Routes>
          <Route element={<Shell />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/accounts" element={<Accounts />} />
            <Route path="/accounts/:accountId" element={<AccountDetailPage />} />
            <Route path="/scanner" element={<Scanner />} />
            <Route path="/graph" element={<GraphExplorer />} />
            <Route path="/groups" element={<Groups />} />
            <Route path="/hunting" element={<Hunting />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/datasets" element={<Datasets />} />
            <Route path="/models" element={<Models />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Dashboard />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </WorkspaceContext.Provider>
  );
}
