import { useState } from "react";
import { LuBell, LuBrain, LuChartColumn, LuDatabase, LuFileText, LuLayoutDashboard, LuLogOut, LuMenu, LuMessageSquareWarning, LuSearch, LuSettings, LuShieldCheck, LuUsers, LuWaypoints } from "react-icons/lu";
import { NavLink, Outlet } from "react-router-dom";
import { useWorkspace } from "../hooks/useWorkspace";

export const NAV = [
  { to: "/", label: "Dashboard", icon: LuLayoutDashboard },
  { to: "/accounts", label: "Account Analysis", icon: LuUsers },
  { to: "/scanner", label: "Message Scanner", icon: LuMessageSquareWarning },
  { to: "/graph", label: "Graph Explorer", icon: LuWaypoints },
  { to: "/groups", label: "Coordinated Groups", icon: LuBrain },
  { to: "/hunting", label: "Threat Hunting", icon: LuSearch },
  { to: "/reports", label: "Reports", icon: LuFileText },
  { to: "/datasets", label: "Dataset Manager", icon: LuDatabase },
  { to: "/models", label: "Model Performance", icon: LuChartColumn },
  { to: "/alerts", label: "Alerts Center", icon: LuBell },
  { to: "/settings", label: "Settings", icon: LuSettings },
];

export function Shell() {
  const { user, analyses, analysis, select, logout } = useWorkspace();
  const [open, setOpen] = useState(false);
  return (
    <div className="flex min-h-screen">
      <aside className={`fixed inset-y-0 z-20 w-60 shrink-0 border-r border-edge bg-panel p-4 transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="mb-6 flex items-center gap-2 text-lg font-bold text-white"><LuShieldCheck className="text-aqua drop-shadow-[0_0_8px_#22d3ee]" size={26} /> SocialGraph AI</div>
        <nav className="space-y-1">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)}
              className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition ${isActive ? "bg-gradient-to-r from-violet/30 to-azure/10 text-white shadow-[inset_3px_0_0_#8b5cf6]" : "text-slate-400 hover:bg-raised hover:text-white"}`}>
              <Icon size={17} />{label}
            </NavLink>))}
        </nav>
      </aside>
      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-10 flex flex-wrap items-center gap-3 border-b border-edge bg-ink/85 px-4 py-3 backdrop-blur">
          <button className="btn-ghost lg:hidden" aria-label="Menu" onClick={() => setOpen(!open)}><LuMenu /></button>
          <select aria-label="Analysis" className="input max-w-xs" value={analysis?.id ?? ""} onChange={(e) => select(Number(e.target.value))} disabled={!analyses.length}>
            {!analyses.length && <option value="">No analysis yet</option>}
            {analyses.map((a) => <option key={a.id} value={a.id}>#{a.id} · {a.dataset_name}</option>)}
          </select>
          <span className="ml-auto text-sm text-slate-400">{user.name}</span>
          <button className="btn-ghost" onClick={logout}><LuLogOut /> Sign out</button>
        </header>
        {analysis?.is_demo === 1 && <div className="border-b border-amber-400/30 bg-amber-400/10 px-4 py-1.5 text-center text-xs font-semibold tracking-wide text-amber-200">DEMO MODE: synthetic data. No real accounts or threats are shown.</div>}
        <main className="mx-auto max-w-[1500px] p-4 lg:p-6"><Outlet /></main>
      </div>
    </div>
  );
}
