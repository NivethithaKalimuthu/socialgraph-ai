import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { DataTable } from "../components/DataTable";
import { Badge, Card, ErrorBox, PageHeader, State } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { useWorkspace } from "../hooks/useWorkspace";
import { api, query } from "../services/api";
import type { Alert } from "../types";

const STATUSES = ["open", "investigating", "dismissed", "resolved"];

export function Alerts() {
  const nav = useNavigate();
  const { select } = useWorkspace();
  const [status, setStatus] = useState("open");
  const [priority, setPriority] = useState("");
  const [kind, setKind] = useState("");
  const [error, setError] = useState("");
  const res = useApi<Alert[]>(`/alerts${query({ status, priority, kind })}`);
  const filter = (label: string, value: string, set: (v: string) => void, options: string[]) => (
    <select className="input max-w-40" aria-label={label} value={value} onChange={(e) => set(e.target.value)}><option value="">All {label}</option>{options.map((o) => <option key={o}>{o}</option>)}</select>);
  return (
    <>
      <PageHeader title="Alerts Center" subtitle="Triage high-risk accounts and coordinated patterns">
        {filter("statuses", status, setStatus, STATUSES)}{filter("priorities", priority, setPriority, ["P1", "P2", "P3"])}{filter("types", kind, setKind, ["account", "group"])}
      </PageHeader>
      {error && <ErrorBox message={error} />}
      <Card>
        <State loading={res.loading && !res.data} error={res.error} retry={res.reload}>
          <DataTable rows={res.data ?? []} rowKey={(a) => a.id} columns={[
            { key: "p", label: "Priority", value: (a) => a.priority, render: (a) => <Badge level={a.level}>{a.priority}</Badge> },
            { key: "t", label: "Alert", value: (a) => `${a.title} ${a.detail}`, render: (a) => <><b>{a.title}</b>{a.is_demo ? <span className="ml-1 text-xs text-amber-200">DEMO</span> : null}<div className="text-xs text-slate-400">{a.detail}</div></> },
            { key: "a", label: "Analysis", value: (a) => a.analysis_id },
            { key: "s", label: "Status", value: (a) => a.status, render: (a) => <select className="input w-36" aria-label={`Status of alert ${a.id}`} value={a.status}
              onChange={(e) => api.send("PATCH", `/alerts/${a.id}`, { status: e.target.value }).then(res.reload).catch((x: Error) => setError(x.message))}>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select> },
            { key: "x", label: "Open", value: () => "", render: (a) => <button className="btn-ghost" onClick={() => { select(a.analysis_id); nav(a.kind === "group" ? "/groups" : `/accounts/${encodeURIComponent(a.target)}`); }}>Investigate</button> },
          ]} />
        </State>
      </Card>
    </>
  );
}
