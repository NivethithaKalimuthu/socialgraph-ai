import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { DataTable } from "../components/DataTable";
import { Card, ErrorBox, Loading, PageHeader, State } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { useWorkspace } from "../hooks/useWorkspace";
import { api } from "../services/api";
import type { Dataset } from "../types";

export function Datasets() {
  const { refresh } = useWorkspace();
  const nav = useNavigate();
  const list = useApi<Dataset[]>("/datasets");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  async function run(label: string, action: () => Promise<unknown>) {
    setBusy(label); setError("");
    try { await action(); list.reload(); await refresh(); return true; }
    catch (e) { setError((e as Error).message); return false; } finally { setBusy(""); }
  }
  return (
    <>
      <PageHeader title="Dataset Manager" subtitle="Upload authorised data only. Do not include private data you have no right to process.">
        <button className="btn-ghost" disabled={!!busy} onClick={() => run("Loading demo data", () => api.send("POST", "/datasets/demo"))}>Load synthetic demo data</button>
        <label className="btn">Upload .json / .zip<input type="file" accept=".json,.zip" className="hidden" disabled={!!busy}
          onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ""; if (file) run("Uploading", () => api.upload(file)); }} /></label>
      </PageHeader>
      {error && <ErrorBox message={error} />}
      {busy && <Card className="mb-4"><Loading /><p className="text-center text-sm">{busy}…</p></Card>}
      <Card>
        <State loading={list.loading && !list.data} error={list.error} retry={list.reload}>
          <DataTable rows={list.data ?? []} rowKey={(d) => d.id} columns={[
            { key: "n", label: "Name", value: (d) => d.name, render: (d) => <>{d.name} {d.is_demo ? <span className="rounded bg-amber-400/20 px-1 text-xs text-amber-200">DEMO</span> : null}</> },
            { key: "a", label: "Accounts", value: (d) => d.accounts }, { key: "p", label: "Posts", value: (d) => d.posts }, { key: "i", label: "Interactions", value: (d) => d.interactions },
            { key: "x", label: "Actions", value: () => "", render: (d) => <span className="flex gap-2">
              <button className="btn" disabled={!!busy} onClick={async () => { if (await run("Analysing", () => api.send("POST", `/datasets/${d.id}/analyze`))) nav("/"); }}>Analyse</button>
              <button className="btn-ghost" disabled={!!busy} onClick={() => confirm(`Delete "${d.name}" with its analyses and alerts?`) && run("Deleting", () => api.send("DELETE", `/datasets/${d.id}`))}>Delete</button></span> },
          ]} />
        </State>
      </Card>
    </>
  );
}
