import { useState, type FormEvent } from "react";
import { Card, Empty, ErrorBox, Loading, PageHeader, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { MessageResult } from "../types";

export function Scanner() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<MessageResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const history = useApi<{ id: number; text: string; label: string; confidence: number }[]>("/messages/history");
  async function scan(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError(""); setResult(null);
    try { setResult(await api.send<MessageResult>("POST", "/messages/analyze", { text })); history.reload(); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return (
    <>
      <PageHeader title="Message Scanner" subtitle="Scam, phishing, promotion and impersonation classification with link checks" />
      <div className="grid gap-4 xl:grid-cols-2">
        <Card title="Message">
          <form onSubmit={scan}>
            <textarea className="input h-40" aria-label="Message text" value={text} onChange={(e) => setText(e.target.value)} maxLength={5000} placeholder="Paste a message to analyse. Links are inspected offline and never opened." />
            <button className="btn mt-3" disabled={busy || !text.trim()}>Analyse message</button>
          </form>
          {error && <ErrorBox message={error} />}
        </Card>
        <Card title="Result">
          {busy ? <Loading /> : !result ? <Empty text="Results appear here." /> : <div className="space-y-3 text-sm">
            <div className="text-2xl font-bold capitalize text-white">{words(result.label)}</div>
            {result.uncertain && <ErrorBox message={`Uncertain: low model confidence or unfamiliar wording (best guess: ${words(result.predicted_label)}). Needs human review.`} />}
            <p>Model confidence {pct(result.confidence)} · threat score {pct(result.threat_score)} · seen before {result.times_seen_before}×</p>
            {Object.entries(result.class_scores).map(([k, v]) => <div key={k} className="flex items-center gap-2"><span className="w-28 capitalize">{words(k)}</span><div className="h-2 flex-1 rounded bg-raised"><div className="h-2 rounded bg-gradient-to-r from-violet to-aqua" style={{ width: pct(v) }} /></div><span className="w-14 text-right">{pct(v)}</span></div>)}
            <div><span className="label">Terms supporting the prediction</span>{result.top_terms.map((t) => <span key={t.term} className="mr-1 inline-block rounded-lg bg-violet/20 px-2 py-0.5">{t.term}</span>)}</div>
            {result.links.map((l) => <div key={l.url} className="rounded-xl border border-edge p-2 break-all"><b>{l.host}</b>: {l.reasons.join("; ") || "no heuristic warnings (not proof of safety)"}</div>)}
          </div>}
        </Card>
        <Card title="Recent scans" className="xl:col-span-2">
          {history.error ? <ErrorBox message={history.error} retry={history.reload} /> : history.data?.length ? <ul className="divide-y divide-edge/60 text-sm">
            {history.data.map((m) => <li key={m.id} className="flex justify-between gap-3 py-2"><button className="cursor-pointer truncate text-left hover:text-aqua" onClick={() => setText(m.text)}>{m.text}</button><span className="whitespace-nowrap capitalize text-slate-400">{words(m.label)} · {pct(m.confidence)}</span></li>)}
          </ul> : history.loading ? <Loading /> : <Empty text="No scans yet." />}
        </Card>
      </div>
    </>
  );
}
