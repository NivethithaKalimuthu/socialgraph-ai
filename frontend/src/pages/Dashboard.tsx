import { LuBell, LuBrain, LuMessageSquareWarning, LuShieldAlert, LuUsers } from "react-icons/lu";
import { Link, useNavigate } from "react-router-dom";
import { CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DataTable } from "../components/DataTable";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { ThreatGraph } from "../components/ThreatGraph";
import { Badge, Card, Empty, LEVEL_COLORS, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import type { Analysis, Dashboard as Data, GraphData, Level, ModelReports } from "../types";

const tooltip = { background: "#151d35", border: "1px solid #232d4d", borderRadius: 12 };

export function Dashboard() {
  return <NeedAnalysis>{(a) => <Body analysis={a} />}</NeedAnalysis>;
}

function Body({ analysis }: { analysis: Analysis }) {
  const nav = useNavigate();
  const dash = useApi<Data>(`/dashboard?analysis_id=${analysis.id}`);
  const graph = useApi<GraphData>(`/analyses/${analysis.id}/graph?limit=80`);
  const models = useApi<ModelReports>("/models");
  const d = dash.data;
  return (
    <State loading={dash.loading} error={dash.error} retry={dash.reload}>
      {d?.analysis && <>
        <PageHeader title="Threat Overview" subtitle={`${analysis.dataset_name} · analysed ${new Date(analysis.created_at).toLocaleString()}`} />
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
          {([["Accounts analysed", d.cards.accounts, LuUsers, "#3b82f6", "/accounts"], ["Suspicious accounts", d.cards.suspicious, LuShieldAlert, "#fb923c", "/accounts"],
            ["Scam messages", d.cards.scam_messages, LuMessageSquareWarning, "#8b5cf6", "/hunting"], ["Coordinated groups", d.cards.groups, LuBrain, "#22d3ee", "/groups"],
            ["High-risk alerts", d.cards.high_alerts, LuBell, "#f43f5e", "/alerts"]] as const).map(([label, value, Icon, color, to]) => (
            <Link key={label} to={to} className="card block">
              <span className="inline-flex rounded-xl p-2" style={{ background: `${color}22`, color, boxShadow: `0 0 16px ${color}44` }}><Icon size={20} /></span>
              <div className="mt-3 text-3xl font-bold text-white">{value.toLocaleString()}</div><div className="text-xs text-slate-400">{label}</div>
            </Link>))}
        </div>
        <p className="mt-2 text-xs text-slate-500">Suspicious means high or critical risk. Scam messages are model classifications ({d.cards.phishing_messages} more were classed as phishing), not verified cases.</p>

        <div className="mt-4 grid gap-4 xl:grid-cols-3">
          <Card title="Threat activity" className="xl:col-span-2">
            {d.timeline.length ? <ResponsiveContainer width="100%" height={260}>
              <LineChart data={d.timeline}>
                <CartesianGrid stroke="#232d4d" strokeDasharray="3 3" /><XAxis dataKey="date" stroke="#64748b" fontSize={11} /><YAxis stroke="#64748b" fontSize={11} />
                <Tooltip contentStyle={tooltip} /><Legend />
                <Line type="monotone" dataKey="other" name="Other messages" stroke="#3b82f6" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="flagged" name="Flagged messages" stroke="#22d3ee" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer> : <Empty text="This dataset has no timestamps." />}
          </Card>
          <Card title="Risk distribution">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={Object.entries(d.risk_distribution).map(([name, value]) => ({ name, value }))} dataKey="value" nameKey="name" innerRadius={62} outerRadius={92} paddingAngle={3} stroke="none">
                  {Object.keys(d.risk_distribution).map((k) => <Cell key={k} fill={LEVEL_COLORS[k as Level]} />)}
                </Pie>
                <Tooltip contentStyle={tooltip} /><Legend />
              </PieChart>
            </ResponsiveContainer>
          </Card>
          <Card title="Threat network" className="xl:col-span-2" action={<Link className="text-sm text-aqua" to="/graph">Explore →</Link>}>
            <State loading={graph.loading} error={graph.error} retry={graph.reload}>
              {graph.data && <ThreatGraph data={graph.data} height={360} onSelect={(id) => nav(`/accounts/${encodeURIComponent(id)}`)} />}
            </State>
          </Card>
          <Card title="Recent threat alerts" action={<Link className="text-sm text-aqua" to="/alerts">All →</Link>}>
            {d.alerts.length ? <ul className="space-y-2">{d.alerts.map((al) => (
              <li key={al.id} className="rounded-xl border border-edge bg-raised/60 p-3">
                <div className="flex items-center gap-2"><Badge level={al.level}>{al.priority}</Badge><span className="text-sm font-medium">{al.title}</span></div>
                <p className="mt-1 line-clamp-2 text-xs text-slate-400">{al.detail}</p>
              </li>))}</ul> : <Empty text="No alerts for this analysis." />}
          </Card>
          <Card title="Top suspicious accounts" className="xl:col-span-2">
            <DataTable rows={d.top_accounts} rowKey={(r) => r.id} onRow={(r) => nav(`/accounts/${encodeURIComponent(r.id)}`)} columns={[
              { key: "u", label: "Account", value: (r) => r.username },
              { key: "s", label: "Risk", value: (r) => r.score, render: (r) => pct(r.score) },
              { key: "l", label: "Level", value: (r) => r.level, render: (r) => <Badge level={r.level} /> },
              { key: "t", label: "Indicators", value: (r) => r.threat_types.map(words).join(", ") || "none" },
            ]} />
          </Card>
          <Card title="AI model performance" action={<Link className="text-sm text-aqua" to="/models">Details →</Link>}>
            <State loading={models.loading} error={models.error} retry={models.reload}>
              {models.data && Object.keys(models.data.reports).length ? <ul className="space-y-3">{Object.entries(models.data.reports).map(([name, r]) => {
                const m = r.models[r.selected_model];
                return <li key={name}>
                  <div className="flex justify-between text-sm"><span className="capitalize">{name} · {words(r.selected_model)}</span><span className="text-aqua">F1 {pct(m?.f1)}</span></div>
                  <div className="my-1 h-1.5 rounded bg-raised"><div className="h-1.5 rounded bg-gradient-to-r from-violet to-aqua" style={{ width: `${(m?.f1 ?? 0) * 100}%` }} /></div>
                  <div className="text-xs text-slate-500">Evaluated on: {r.data_source}</div></li>;
              })}</ul> : <Empty text="No evaluation reports. Run the training pipeline." />}
            </State>
          </Card>
        </div>
      </>}
    </State>
  );
}
