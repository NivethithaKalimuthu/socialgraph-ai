import type { ReactNode } from "react";
import { LuInbox, LuLoaderCircle, LuTriangleAlert } from "react-icons/lu";
import type { Level } from "../types";

export const LEVEL_COLORS: Record<Level, string> = { critical: "#f43f5e", high: "#fb923c", medium: "#facc15", low: "#22d3ee" };
export const pct = (v: number | null | undefined) => (v === null || v === undefined ? "n/a" : `${(v * 100).toFixed(1)}%`);
export const words = (s: string) => s.replace(/_/g, " ");

export function PageHeader({ title, subtitle, children }: { title: string; subtitle: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div><h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1><p className="text-sm text-slate-400">{subtitle}</p></div>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  );
}

export function Card({ title, action, className = "", children }: { title?: string; action?: ReactNode; className?: string; children: ReactNode }) {
  return (
    <section className={`card min-w-0 ${className}`}>
      {title && <header className="mb-3 flex items-center justify-between gap-2"><h2 className="font-semibold text-white">{title}</h2>{action}</header>}
      {children}
    </section>
  );
}

export function Badge({ level, children }: { level: Level; children?: ReactNode }) {
  const color = LEVEL_COLORS[level];
  return <span className="whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-semibold capitalize" style={{ color, borderColor: `${color}66`, background: `${color}1a` }}>{children ?? level}</span>;
}

export const Loading = () => <div role="status" className="flex items-center justify-center gap-2 p-10 text-slate-400"><LuLoaderCircle className="animate-spin" /> Loading…</div>;
export const Empty = ({ text, children }: { text: string; children?: ReactNode }) => (
  <div className="flex flex-col items-center gap-3 p-10 text-center text-slate-400"><LuInbox size={28} /><p>{text}</p>{children}</div>
);
export const ErrorBox = ({ message, retry }: { message: string; retry?: () => void }) => (
  <div role="alert" className="my-2 flex items-center gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
    <LuTriangleAlert /> <span className="flex-1">{message}</span>{retry && <button className="btn-ghost" onClick={retry}>Retry</button>}
  </div>
);

export function State({ loading, error, retry, children }: { loading: boolean; error: string; retry?: () => void; children: ReactNode }) {
  if (error) return <ErrorBox message={error} retry={retry} />;
  if (loading) return <Loading />;
  return <>{children}</>;
}
