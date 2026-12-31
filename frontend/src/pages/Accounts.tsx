import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { Badge, Card, Empty, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { query } from "../services/api";
import type { AccountRow, Analysis } from "../types";

export function Accounts() { return <NeedAnalysis>{(a) => <Body analysis={a} />}</NeedAnalysis>; }

function Body({ analysis }: { analysis: Analysis }) {
  const [q, setQ] = useState("");
  const [level, setLevel] = useState("");
  const [sort, setSort] = useState("score");
  const [order, setOrder] = useState("desc");
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [q, level, analysis.id]);
  const res = useApi<{ total: number; size: number; items: AccountRow[] }>(`/analyses/${analysis.id}/accounts${query({ q, level, sort, order, page })}`);
  const pages = res.data ? Math.max(1, Math.ceil(res.data.total / res.data.size)) : 1;
  const head = (key: string, label: string) => (
    <th className="px-3 py-2"><button className="cursor-pointer uppercase hover:text-aqua" onClick={() => { setOrder(sort === key && order === "desc" ? "asc" : "desc"); setSort(key); }}>
      {label} {sort === key ? (order === "desc" ? "↓" : "↑") : ""}</button></th>);
  return (
    <>
      <PageHeader title="Account Analysis" subtitle="Search, filter and investigate individual accounts" />
      <Card>
        <div className="mb-3 flex flex-wrap gap-2">
          <input className="input max-w-xs" aria-label="Search accounts" placeholder="Search username or ID" value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="input max-w-40" aria-label="Risk level" value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="">All levels</option>{["critical", "high", "medium", "low"].map((l) => <option key={l}>{l}</option>)}
          </select>
        </div>
        <State loading={res.loading} error={res.error} retry={res.reload}>
          <div className="overflow-x-auto"><table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-400"><tr>{head("username", "Account")}{head("score", "Risk")}<th className="px-3">LEVEL</th>{head("behaviour_score", "Behaviour")}{head("confidence", "Evidence confidence")}<th className="px-3">INDICATORS</th></tr></thead>
            <tbody>{res.data?.items.map((r) => (
              <tr key={r.id} className="border-t border-edge/60 hover:bg-raised">
                <td className="px-3 py-2"><Link className="text-aqua hover:underline" to={`/accounts/${encodeURIComponent(r.id)}`}>{r.username}</Link></td>
                <td className="px-3">{pct(r.score)}</td><td className="px-3"><Badge level={r.level} /></td><td className="px-3">{pct(r.behaviour_score)}</td>
                <td className="px-3">{pct(r.confidence)}</td><td className="px-3 text-slate-400">{r.threat_types.map(words).join(", ")}</td>
              </tr>))}</tbody>
          </table></div>
          {res.data?.total === 0 && <Empty text="No accounts match these filters." />}
          <div className="mt-3 flex items-center justify-between text-sm text-slate-400">
            <span>{res.data?.total ?? 0} accounts · page {page} of {pages}</span>
            <span className="flex gap-2"><button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <button className="btn-ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button></span>
          </div>
        </State>
      </Card>
    </>
  );
}
