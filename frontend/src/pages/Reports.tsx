import { useState } from "react";
import { LuDownload } from "react-icons/lu";
import { DataTable } from "../components/DataTable";
import { Card, ErrorBox, PageHeader } from "../components/ui";
import { useWorkspace } from "../hooks/useWorkspace";
import { api } from "../services/api";

export function Reports() {
  const { analyses } = useWorkspace();
  const [error, setError] = useState("");
  const download = (id: number, format: string) => api.download(`/analyses/${id}/report?format=${format}`).catch((e: Error) => setError(e.message));
  return (
    <>
      <PageHeader title="Reports" subtitle="Threat history and downloadable investigation reports" />
      {error && <ErrorBox message={error} />}
      <Card>
        <DataTable rows={analyses} rowKey={(a) => a.id} columns={[
          { key: "id", label: "Analysis", value: (a) => a.id },
          { key: "d", label: "Dataset", value: (a) => a.dataset_name + (a.is_demo ? " (DEMO)" : "") },
          { key: "t", label: "Date", value: (a) => a.created_at, render: (a) => new Date(a.created_at).toLocaleString() },
          { key: "h", label: "High + critical", value: (a) => a.summary.levels.high + a.summary.levels.critical },
          { key: "g", label: "Groups", value: (a) => a.summary.groups },
          { key: "x", label: "Download", value: () => "", render: (a) => <span className="flex gap-1">{["pdf", "csv", "json"].map((f) => <button key={f} className="btn-ghost uppercase" onClick={() => download(a.id, f)}><LuDownload />{f}</button>)}</span> },
        ]} />
      </Card>
    </>
  );
}
