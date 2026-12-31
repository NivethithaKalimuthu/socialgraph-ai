import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { NeedAnalysis } from "../components/NeedAnalysis";
import { ThreatGraph } from "../components/ThreatGraph";
import { Badge, Card, Empty, PageHeader, State, pct } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { query } from "../services/api";
import type { AccountDetail, Analysis, GraphData } from "../types";

export function GraphExplorer() { return <NeedAnalysis>{(a) => <Body analysis={a} />}</NeedAnalysis>; }

type Data = GraphData & { analysis: { summary: Record<string, number>; unusual: { type: string; detail: string; account?: string; community?: number }[] } };

function Body({ analysis }: { analysis: Analysis }) {
  const [params] = useSearchParams();
  const [account, setAccount] = useState(params.get("account") ?? "");
  const [kinds, setKinds] = useState(["follow", "interaction", "shared_content"]);
  const [minWeight, setMinWeight] = useState(1);
  const [limit, setLimit] = useState(150);
  const [picked, setPicked] = useState<string | null>(params.get("account"));
  const res = useApi<Data>(kinds.length ? `/analyses/${analysis.id}/graph${query({ account, kinds: kinds.join(","), min_weight: minWeight, limit })}` : null);
  const detail = useApi<AccountDetail>(picked ? `/analyses/${analysis.id}/accounts/${encodeURIComponent(picked)}` : null);
  return (
    <>
      <PageHeader title="Graph Explorer" subtitle="Follows, repeated interactions and shared links between accounts" />
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-4 text-sm">
          {["follow", "interaction", "shared_content"].map((k) => <label key={k} className="flex items-center gap-1"><input type="checkbox" checked={kinds.includes(k)} onChange={() => setKinds(kinds.includes(k) ? kinds.filter((x) => x !== k) : [...kinds, k])} />{k.replace("_", " ")}</label>)}
          <label>Min weight <input type="number" min={1} max={20} className="input ml-1 inline-block w-20" value={minWeight} onChange={(e) => setMinWeight(Number(e.target.value) || 1)} /></label>
          <label>Max nodes <select className="input ml-1 inline-block w-24" value={limit} onChange={(e) => setLimit(Number(e.target.value))}>{[50, 150, 300, 600].map((n) => <option key={n}>{n}</option>)}</select></label>
          {account && <button className="btn-ghost" onClick={() => setAccount("")}>Clear focus on {account}</button>}
        </div>
      </Card>
      <div className="grid gap-4 xl:grid-cols-4">
        <Card className="xl:col-span-3">
          {!kinds.length ? <Empty text="Select at least one relationship type." /> :
            <State loading={res.loading} error={res.error} retry={res.reload}>
              {res.data?.nodes.length ? <ThreatGraph data={res.data} height={580} onSelect={setPicked} /> : <Empty text="Nothing matches these filters." />}
            </State>}
        </Card>
        <div className="space-y-4">
          <Card title="Selected account">
            {!picked ? <Empty text="Click a node." /> : <State loading={detail.loading} error={detail.error}>
              {detail.data && <div className="space-y-2 text-sm"><b>{detail.data.username}</b> <Badge level={detail.data.level} /><p>Risk {pct(detail.data.score)}</p><p className="text-slate-400">{detail.data.evidence[0]}</p>
                <button className="btn-ghost" onClick={() => setAccount(picked)}>Focus neighbourhood</button> <Link className="btn-ghost" to={`/accounts/${encodeURIComponent(picked)}`}>Investigate</Link></div>}
            </State>}
          </Card>
          <Card title="Unusual structures">
            {res.data?.analysis.unusual.length ? <ul className="space-y-1 text-sm">{res.data.analysis.unusual.slice(0, 12).map((u, i) => <li key={i}>{u.type.replace("_", " ")}: {u.detail}</li>)}</ul> : <p className="text-sm text-slate-400">None detected.</p>}
          </Card>
        </div>
      </div>
    </>
  );
}
