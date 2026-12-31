import { useEffect, useState, type FormEvent } from "react";
import { Card, ErrorBox, PageHeader, State } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

interface Risk { weights: Record<string, number>; levels: Record<string, number>; anomaly_blend: number }

export function Settings() {
  const res = useApi<{ risk: Risk; default: Risk; system: Record<string, string | boolean> }>("/settings");
  const [risk, setRisk] = useState<Risk | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  useEffect(() => { if (res.data) setRisk(res.data.risk); }, [res.data]);
  async function save(e: FormEvent) {
    e.preventDefault(); setError(""); setMessage("");
    try { await api.send("PUT", "/settings", risk); setMessage("Saved. Applies to the next analysis you run."); }
    catch (x) { setError((x as Error).message); }
  }
  const field = (group: "weights" | "levels", key: string) => (
    <label key={key}><span className="label">{key}</span><input className="input" type="number" min={0} max={1} step={0.05} value={risk![group][key]}
      onChange={(e) => setRisk({ ...risk!, [group]: { ...risk![group], [key]: Number(e.target.value) } })} /></label>);
  return (
    <>
      <PageHeader title="Settings" subtitle="Risk aggregation and system status" />
      <State loading={res.loading} error={res.error} retry={res.reload}>
        {risk && res.data && <div className="grid gap-4 xl:grid-cols-2">
          <Card title="Risk aggregation">
            <form onSubmit={save} className="space-y-4">
              <p className="text-sm text-slate-400">Score = weighted mean of the available components.</p>
              <div className="grid grid-cols-2 gap-3">{Object.keys(risk.weights).map((k) => field("weights", k))}</div>
              <span className="label">Level thresholds</span>
              <div className="grid grid-cols-3 gap-3">{Object.keys(risk.levels).map((k) => field("levels", k))}</div>
              {error && <ErrorBox message={error} />}{message && <p className="text-sm text-aqua">{message}</p>}
              <div className="flex gap-2"><button className="btn">Save</button><button type="button" className="btn-ghost" onClick={() => setRisk(res.data!.default)}>Restore defaults</button></div>
            </form>
          </Card>
          <Card title="System"><ul className="space-y-1 text-sm">{Object.entries(res.data.system).map(([k, v]) => <li key={k} className="flex justify-between capitalize"><span>{k}</span><span className="text-aqua">{typeof v === "boolean" ? (v ? "enabled" : "not configured") : v}</span></li>)}</ul></Card>
        </div>}
      </State>
    </>
  );
}
