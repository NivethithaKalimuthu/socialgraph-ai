import { Link, useParams } from "react-router-dom";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { Badge, Card, Empty, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import type { AccountDetail, Analysis } from "../types";

export function AccountDetailPage() { return <NeedAnalysis>{(a) => <Body analysis={a} />}</NeedAnalysis>; }

function Body({ analysis }: { analysis: Analysis }) {
  const { accountId = "" } = useParams();
  const res = useApi<AccountDetail>(`/analyses/${analysis.id}/accounts/${encodeURIComponent(accountId)}`);
  const a = res.data;
  return (
    <State loading={res.loading} error={res.error} retry={res.reload}>
      {a && <>
        <PageHeader title={a.username} subtitle={`Account ${a.id} · investigation priority ${a.priority}`}>
          <Badge level={a.level} />
          <Link className="btn-ghost" to={`/graph?account=${encodeURIComponent(a.id)}`}>View connections</Link>
          {a.group_id && <Link className="btn-ghost" to="/groups">Group {a.group_id}</Link>}
        </PageHeader>
        <div className="grid gap-4 xl:grid-cols-2">
          <Card title={`Risk score ${pct(a.score)}`}>
            {Object.entries(a.components).map(([k, v]) => <div key={k} className="mb-2">
              <div className="flex justify-between text-sm capitalize"><span>{k}</span><span>{pct(v)}</span></div>
              <div className="h-2 rounded bg-raised"><div className="h-2 rounded bg-gradient-to-r from-violet to-aqua" style={{ width: `${(v ?? 0) * 100}%` }} /></div></div>)}
            <p className="mt-3 text-xs text-slate-500">Evidence confidence {pct(a.confidence)}. This ranks accounts for review and is not a probability of wrongdoing.</p>
          </Card>
          <Card title="Evidence"><ul className="list-disc space-y-2 pl-5 text-sm">{a.evidence.map((e) => <li key={e}>{e}</li>)}</ul></Card>
          <Card title={`What moved the behaviour score (${a.behaviour.explanation_method})`} className="xl:col-span-2">
            <ResponsiveContainer width="100%" height={220}>
              <BarChart layout="vertical" data={a.behaviour.top_features.map((f) => ({ ...f, name: words(f.feature) }))} margin={{ left: 80 }}>
                <XAxis type="number" stroke="#64748b" fontSize={11} /><YAxis type="category" dataKey="name" stroke="#94a3b8" fontSize={11} width={150} />
                <Tooltip contentStyle={{ background: "#151d35", border: "1px solid #232d4d" }} />
                <Bar dataKey="contribution">{a.behaviour.top_features.map((f) => <Cell key={f.feature} fill={f.contribution > 0 ? "#f43f5e" : "#22d3ee"} />)}</Bar>
              </BarChart>
            </ResponsiveContainer>
            <p className="text-xs text-slate-500">Anomaly score {pct(a.behaviour.anomaly_score)} · {a.behaviour.missing_features} features missing and imputed.</p>
          </Card>
          <Card title="Messages (up to 30)" className="xl:col-span-2">
            {a.messages.length ? <ul className="divide-y divide-edge/60">{a.messages.map((m, i) => <li key={i} className="flex flex-wrap justify-between gap-2 py-2 text-sm">
              <span className="break-all">{m.text}</span><span className="text-xs text-slate-400">{words(m.label)} · {pct(m.threat_score)}</span></li>)}</ul> : <Empty text="No messages for this account." />}
          </Card>
        </div>
      </>}
    </State>
  );
}
