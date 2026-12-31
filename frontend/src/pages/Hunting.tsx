import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { DataTable } from "../components/DataTable";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { Badge, Card, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { query } from "../services/api";
import type { AccountRow, Analysis } from "../types";

export function Hunting() { return <NeedAnalysis>{(a) => <Body analysis={a} />}</NeedAnalysis>; }

function Body({ analysis }: { analysis: Analysis }) {
  const nav = useNavigate();
  const [filters, setFilters] = useState("");
  const res = useApi<{ total: number; items: AccountRow[] }>(`/analyses/${analysis.id}/hunt${filters}`);
  function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setFilters(query({ keyword: String(f.get("keyword")), label: String(f.get("label")), min_score: Number(f.get("min_score")) / 100,
      min_duplicate: Number(f.get("min_duplicate")) / 100, grouped: f.get("grouped") === "on" }));
  }
  return (
    <>
      <PageHeader title="Threat Hunting" subtitle="Combine content, behaviour and coordination conditions" />
      <Card className="mb-4">
        <form onSubmit={run} onReset={() => setFilters("")} className="grid gap-3 md:grid-cols-3">
          <label><span className="label">Message or URL contains</span><input className="input" name="keyword" placeholder="e.g. verify or .xyz" /></label>
          <label><span className="label">Indicator</span><select className="input" name="label"><option value="">Any</option>{["scam", "phishing", "promotional", "impersonation", "coordinated_activity"].map((l) => <option key={l} value={l}>{words(l)}</option>)}</select></label>
          <label><span className="label">Minimum risk %</span><input className="input" type="number" name="min_score" min={0} max={100} defaultValue={0} /></label>
          <label><span className="label">Minimum repeated content %</span><input className="input" type="number" name="min_duplicate" min={0} max={100} defaultValue={0} /></label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="grouped" /> Only members of coordinated groups</label>
          <div className="flex items-end gap-2"><button className="btn">Run hunt</button><button type="reset" className="btn-ghost">Reset</button></div>
        </form>
      </Card>
      <Card title={res.data ? `${res.data.total} matching accounts` : "Results"}>
        <State loading={res.loading} error={res.error} retry={res.reload}>
          {res.data && <DataTable rows={res.data.items} rowKey={(r) => r.id} onRow={(r) => nav(`/accounts/${encodeURIComponent(r.id)}`)} columns={[
            { key: "u", label: "Account", value: (r) => r.username },
            { key: "s", label: "Risk", value: (r) => r.score, render: (r) => pct(r.score) },
            { key: "l", label: "Level", value: (r) => r.level, render: (r) => <Badge level={r.level} /> },
            { key: "d", label: "Repeated", value: (r) => r.duplicate_ratio ?? 0, render: (r) => pct(r.duplicate_ratio) },
            { key: "m", label: "Matching message", value: (r) => r.matches?.[0] ?? r.threat_types.map(words).join(", ") },
          ]} />}
        </State>
      </Card>
    </>
  );
}
