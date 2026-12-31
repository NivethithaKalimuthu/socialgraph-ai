import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, Empty, PageHeader, State, pct, words } from "../components/ui";
import { useApi } from "../hooks/useApi";
import type { ModelReports } from "../types";

export function Models() {
  const res = useApi<ModelReports>("/models");
  const d = res.data;
  return (
    <>
      <PageHeader title="Model Performance" subtitle="Measured results from the training pipelines. Each table states its data source." />
      <State loading={res.loading} error={res.error} retry={res.reload}>
        {d && <div className="space-y-4">
          <Card title="Live monitoring (your message scans)">
            <p className="text-sm">{d.monitoring.predictions} predictions · uncertain {pct(d.monitoring.uncertain_rate)} · mean confidence {pct(d.monitoring.mean_confidence)}</p>
          </Card>
          {Object.entries(d.reports).map(([name, r]) => <Card key={name} title={`${name[0].toUpperCase()}${name.slice(1)} models`}>
            <p className="mb-2 text-xs text-amber-200">Data: {r.data_source}{r.data_source.includes("synthetic") ? ". Synthetic results say nothing about real-world accuracy." : ""}</p>
            <div className="overflow-x-auto"><table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-400"><tr>{["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "FPR", "FNR", "Confusion matrix"].map((h) => <th key={h} className="px-2 py-1">{h}</th>)}</tr></thead>
              <tbody>{Object.entries(r.models).map(([m, v]) => <tr key={m} className="border-t border-edge/60">
                <td className="px-2 py-2">{words(m)}{m === r.selected_model && <span className="ml-1 text-aqua">●</span>}</td>
                {v.status ? <td colSpan={8} className="px-2 text-slate-500">{v.status}</td> : <>
                  {[v.accuracy, v.precision, v.recall, v.f1, v.roc_auc, v.false_positive_rate, v.false_negative_rate].map((x, i) => <td key={i} className="px-2">{pct(x)}</td>)}
                  <td className="px-2 font-mono text-xs">{v.confusion_matrix?.map((row) => row.join(" ")).join(" / ")}</td></>}
              </tr>)}</tbody>
            </table></div>
            {r.group_level && <p className="mt-3 text-sm">Group level: {Object.entries(r.group_level).map(([k, v]) => `${words(k)} ${v}`).join(" · ")}</p>}
            {r.feature_importance && <ResponsiveContainer width="100%" height={300}>
              <BarChart layout="vertical" data={Object.entries(r.feature_importance).map(([k, v]) => ({ name: words(k), importance: v }))}>
                <XAxis type="number" stroke="#64748b" /><YAxis type="category" dataKey="name" width={170} stroke="#94a3b8" fontSize={11} /><Tooltip contentStyle={{ background: "#151d35" }} /><Bar dataKey="importance" fill="#8b5cf6" />
              </BarChart></ResponsiveContainer>}
          </Card>)}
          {!Object.keys(d.reports).length && <Card><Empty text="No evaluation reports found." /></Card>}
        </div>}
      </State>
    </>
  );
}
