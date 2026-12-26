"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { RunTable, RunView } from "@/components/run";
import { Alert, Head, Loading } from "@/components/ui";
import { api, message, type RunSummary } from "@/lib/api";
import { useApp, useLoad } from "@/lib/state";

export default function AgentPage() {
  const { id } = useParams<{ id: string }>(), { agents, workspace, status } = useApp(), a = agents.find((x) => x.id === id);
  const [q, setQ] = useState<string | null>(null), [cap, setCap] = useState(""), [web, setWeb] = useState(false), [run, setRun] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null), [busy, setBusy] = useState(false);
  const { data, reload } = useLoad<{ runs: RunSummary[] }>(workspace && a ? `/workspaces/${workspace.id}/runs?agent=${id}&limit=8` : null);
  useEffect(() => { setRun(null); }, [workspace?.id]);
  if (!a) return agents.length ? <Alert>There is no agent called “{id}”.</Alert> : <Loading />;
  const text = q ?? a.example;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); if (!workspace) return; setBusy(true); setErr(null);
    try {
      const options = { ...(id === "strategy" && cap ? { capacity_weeks: Number(cap) } : {}), ...(id === "competitive" && web ? { web_research: true } : {}) };
      setRun((await api<{ id: string }>(`/workspaces/${workspace.id}/runs`, { json: { agent: id, question: text, options } })).id); reload();
    } catch (x) { setErr(message(x)); } finally { setBusy(false); }
  };
  return <>
    <Head title={a.name} sub={a.description} />
    <form className="card form" onSubmit={submit}>
      <label>{id === "prd" ? "Your idea" : "What do you want to know?"}<textarea rows={id === "prd" ? 4 : 2} required minLength={3} maxLength={4000} value={text} onChange={(e) => setQ(e.target.value)} /></label>
      {id === "strategy" && <label>Capacity in person-weeks (optional)<input type="number" min="0.5" max="1000" step="0.5" value={cap} onChange={(e) => setCap(e.target.value)} /></label>}
      {id === "competitive" && status?.mode === "live" && !status.on_plan && <label className="check"><input type="checkbox" checked={web} onChange={(e) => setWeb(e.target.checked)} />Also search the web. This costs extra, and your question is used for the search</label>}
      <p className="muted">Needs: {a.needs}</p><div><button className="primary" disabled={busy || text.trim().length < 3}>{id === "prd" ? "Write the PRD" : "Run"}</button></div>{err && <Alert>{err}</Alert>}
    </form>
    {run && <RunView key={run} id={run} />}
    <section className="card"><h2>Earlier runs</h2>{data ? <RunTable runs={data.runs} /> : <Loading />}</section>
  </>;
}
