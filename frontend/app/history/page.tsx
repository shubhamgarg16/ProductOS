"use client";
import { useState } from "react";
import { RunTable } from "@/components/run";
import { Alert, Head, Loading } from "@/components/ui";
import { NAMES, type RunSummary } from "@/lib/api";
import { useApp, useLoad } from "@/lib/state";

const SIZE = 25;
export default function History() {
  const { workspace } = useApp(), [agent, setAgent] = useState(""), [status, setStatus] = useState(""), [page, setPage] = useState(0);
  const { data, error } = useLoad<{ total: number; runs: RunSummary[] }>(workspace && `/workspaces/${workspace.id}/runs?limit=${SIZE}&offset=${page * SIZE}&agent=${agent}&status=${status}`);
  return <><Head title="History" sub="Every run, with its question, data, steps and result. Choose an agent to include runs the copilot started." />
    <div className="row"><label>Agent<select value={agent} onChange={(e) => { setAgent(e.target.value); setPage(0); }}><option value="">All, started by you</option>{Object.entries(NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
      <label>Status<select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}><option value="">Any</option><option value="succeeded">Done</option><option value="failed">Failed</option><option value="running">Running</option></select></label></div>
    {error && <Alert>{error}</Alert>}
    <section className="card">{data ? <RunTable runs={data.runs} /> : <Loading />}
      {data && data.total > SIZE && <div className="row"><button disabled={!page} onClick={() => setPage(page - 1)}>Newer</button><span>Page {page + 1} of {Math.ceil(data.total / SIZE)}</span><button disabled={(page + 1) * SIZE >= data.total} onClick={() => setPage(page + 1)}>Older</button></div>}</section></>;
}
