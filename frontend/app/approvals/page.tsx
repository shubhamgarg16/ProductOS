"use client";
import Link from "next/link";
import { useState } from "react";
import { Alert, Head, Loading, StatusTag } from "@/components/ui";
import { api, message, when, type Action } from "@/lib/api";
import { useApp, useLoad } from "@/lib/state";

export default function Approvals() {
  const { workspace, status } = useApp(), { data, error, reload } = useLoad<Action[]>(workspace && `/workspaces/${workspace.id}/actions`);
  const [err, setErr] = useState<string | null>(null), [busy, setBusy] = useState(false);
  const decide = async (a: Action, what: "approve" | "reject") => { setBusy(true); setErr(null); try { await api(`/actions/${a.id}/${what}`, { method: "POST" }); } catch (e) { setErr(message(e)); } finally { setBusy(false); reload(); } };
  return <><Head title="Approvals" sub="Anything that would leave ProductOS waits here. You see the exact text before it is sent." />
    {status && !status.github_token_set && <Alert kind="note">GitHub is not connected, so approving is turned off. Add GITHUB_TOKEN to the .env file and restart.</Alert>}
    {(error || err) && <Alert>{error ?? err}</Alert>}{!data && !error && <Loading />}
    {data && !data.length && <p className="muted">Nothing is waiting. Open a finished run and choose “Draft a GitHub issue”.</p>}
    {data?.map((a) => <section className="card" key={a.id}><div className="row"><StatusTag s={a.status} /><span className="muted">{when(a.created_at)}</span><Link href={`/runs/${a.run_id}`}>Source run</Link></div>
      <h2>Create an issue in {a.payload.repo}</h2><p>Title: {a.payload.title}</p><details open={a.status === "pending"}><summary>Text to send</summary><pre>{a.payload.body}</pre></details>
      {a.result?.url && <p><a href={a.result.url} target="_blank" rel="noreferrer noopener">Open the issue</a></p>}{a.result?.error && <Alert>{a.result.error}</Alert>}
      {a.status === "pending" && <div className="row"><button className="primary" disabled={busy || !status?.github_token_set} onClick={() => void decide(a, "approve")}>Approve and create the issue</button><button disabled={busy} onClick={() => void decide(a, "reject")}>Reject</button></div>}</section>)}</>;
}
