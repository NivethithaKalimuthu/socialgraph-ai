import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bar, BarChart, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { ThreatGraph } from "../components/ThreatGraph";
import { Badge, Card, Empty, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import type { Analysis, Evaluation, GraphData, Group, Summary } from "../types";

export function Groups() { return <NeedAnalysis>{(a) => <Body key={a.id} analysis={a} />}</NeedAnalysis>; }

function Body({ analysis }: { analysis: Analysis }) {
  const nav = useNavigate();
  const res = useApi<{ groups: Group[]; summary: Summary; evaluation: Evaluation | null }>(`/analyses/${analysis.id}/groups`);
  const [selected, setSelected] = useState(1);
  const group = res.data?.groups.find((g) => g.id === selected);
  const graph = useApi<GraphData>(group ? `/analyses/${analysis.id}/graph?group=${group.id}` : null);
  const d = res.data;
  return (
    <>
      <PageHeader title="Coordinated Groups" subtitle="Accounts linked by at least two independent signals. Patterns are not proof of malicious intent." />
      <State loading={res.loading} error={res.error} retry={res.reload}>
        {d && <>
          <div className="mb-4 grid gap-4 xl:grid-cols-2">
            <Card title="Individual vs group detection">
              <p className="text-sm">Flagged individually: <b>{d.summary.individually_flagged}</b> · in groups: <b>{d.summary.group_flagged}</b> · both: <b>{d.summary.both_flagged}</b></p>
              {d.evaluation ? <ResponsiveContainer width="100%" height={200}>
                <BarChart data={(["precision", "recall", "f1"] as const).map((m) => ({ metric: m, individual: d.evaluation!.individual[m], group: d.evaluation!.group[m], either: d.evaluation!.either[m] }))}>
                  <XAxis dataKey="metric" stroke="#94a3b8" /><YAxis domain={[0, 1]} stroke="#64748b" /><Tooltip contentStyle={{ background: "#151d35" }} /><Legend />
                  <Bar dataKey="individual" fill="#3b82f6" /><Bar dataKey="group" fill="#8b5cf6" /><Bar dataKey="either" fill="#22d3ee" />
                </BarChart></ResponsiveContainer> : <p className="mt-3 text-sm text-slate-400">No ground-truth labels in this dataset, so accuracy cannot be measured.</p>}
              {analysis.is_demo === 1 && <p className="text-xs text-amber-200">Measured against synthetic labels only.</p>}
            </Card>
            <Card title="Detected groups">
              {d.groups.length ? <ul className="space-y-2">{d.groups.map((g) => <li key={g.id}><button onClick={() => setSelected(g.id)} className={`flex w-full cursor-pointer items-center justify-between rounded-xl border p-3 text-sm transition ${g.id === selected ? "border-violet bg-violet/15" : "border-edge hover:border-aqua/50"}`}>
                <span>Group {g.id} · {g.size} accounts</span><span className="flex items-center gap-2">coordination {pct(g.coordination_score)} <Badge level={g.level} /></span></button></li>)}</ul> : <Empty text="No coordinated groups detected." />}
            </Card>
          </div>
          {group && <div className="grid gap-4 xl:grid-cols-2">
            <Card title={`Why group ${group.id} was identified`}>
              {Object.entries(group.patterns).map(([k, v]) => <div key={k} className="mb-2 text-sm"><div className="flex justify-between capitalize"><span>{words(k)}</span><span>{pct(v.pair_share)} of pairs</span></div><div className="h-2 rounded bg-raised"><div className="h-2 rounded bg-gradient-to-r from-violet to-aqua" style={{ width: pct(v.pair_share) }} /></div></div>)}
              <p className="mt-3 text-sm">Cohesion {pct(group.cohesion)} · DBSCAN agreement {pct(group.dbscan_support)} · {group.individually_flagged}/{group.size} also flagged individually</p>
              <p className="mt-1 text-xs text-amber-200">Status: {group.status}</p>
              <div className="mt-3 flex flex-wrap gap-1">{group.members.map((m, i) => <Link key={m} className="rounded-lg bg-raised px-2 py-0.5 text-xs hover:text-aqua" to={`/accounts/${encodeURIComponent(m)}`}>{group.usernames[i]}</Link>)}</div>
            </Card>
            <Card title="Group network"><State loading={graph.loading} error={graph.error} retry={graph.reload}>
              {graph.data && <ThreatGraph data={graph.data} height={340} onSelect={(id) => nav(`/accounts/${encodeURIComponent(id)}`)} />}</State></Card>
          </div>}
        </>}
      </State>
    </>
  );
}
