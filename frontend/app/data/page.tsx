"use client";
import { useEffect, useRef, useState } from "react";
import { Alert, Head, Loading } from "@/components/ui";
import { api, message, num, when, type Dataset, type Product, type Workspace } from "@/lib/api";
import { useApp, useLoad } from "@/lib/state";

type Kind = { kind: string; fields: { name: string; required: boolean }[] };
type Peek = { filename: string; headers: string[]; row_count: number; kind: string | null; mappings: Record<string, Record<string, string>>; sample: Record<string, string>[] };
const ABOUT: Record<string, string> = { events: "Who did what, and when", users: "Sign-up dates", revenue: "Payments and refunds", feedback: "What customers said", roadmap: "Ideas with reach, impact, confidence and effort", competitors: "Who has which feature" };

export default function Data() {
  const { workspace, workspaces, select, refresh } = useApp();
  const { data, error, reload } = useLoad<Dataset[]>(workspace && `/workspaces/${workspace.id}/datasets`), { data: kinds } = useLoad<Kind[]>("/dataset-kinds");
  const [name, setName] = useState(""), [err, setErr] = useState<string | null>(null), [confirm, setConfirm] = useState<string | null>(null);
  const act = async (fn: () => Promise<void>) => { setErr(null); try { await fn(); } catch (e) { setErr(message(e)); } };
  const create = (e: React.FormEvent) => { e.preventDefault(); void act(async () => { const w = await api<Workspace>("/workspaces", { json: { name } }); await refresh(); select(w.id); setName(""); }); };
  const removeWs = () => void act(async () => { await api(`/workspaces/${workspace!.id}`, { method: "DELETE" }); setConfirm(null); select(workspaces[0].id); await refresh(); });
  const removeDs = (id: string) => void act(async () => { await api(`/datasets/${id}`, { method: "DELETE" }); setConfirm(null); reload(); });
  if (!workspace) return <Loading />;
  const demo = workspace.origin === "demo";
  return <>
    <Head title="Data" sub="Each product has its own folder on this computer. A newer file of the same type replaces the older one in every analysis." />
    {err && <Alert>{err}</Alert>}{error && <Alert>{error}</Alert>}
    <form className="card row" onSubmit={create}><label>New product<input required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder="For example: Acme app" /></label><button className={demo ? "primary" : ""}>Add product</button></form>
    {demo ? <Alert kind="note">The demo product holds invented data only. To analyse your own files, add a product first.</Alert> : kinds && <><ProductCard key={`p${workspace.id}`} wid={workspace.id} changed={() => { reload(); void refresh(); }} /><Upload key={workspace.id} wid={workspace.id} kinds={kinds} done={reload} /></>}
    <section className="card"><h2>Files</h2>{!data ? <Loading /> : !data.length ? <p className="muted">No files yet.</p> : <div className="scroll"><table><thead><tr><th>File</th><th>Type</th><th>Rows used</th><th>Rows left out</th><th>Dates</th><th>Added</th><th>Actions</th></tr></thead><tbody>{data.map((d) => <tr key={d.id}>
      <td>{d.filename}{!d.active && <span className="tag">Replaced</span>}</td><td>{d.kind}</td><td>{num(d.profile.rows)}</td><td>{Object.entries(d.profile.rejected).map(([k, v]) => (v ? `${num(v)}: ${k}` : k)).join("; ") || "None"}</td>
      <td>{d.profile.first_date ? `${d.profile.first_date} to ${d.profile.last_date}` : "–"}</td><td>{when(d.created_at)}</td>
      <td><a href={`/api/datasets/${d.id}/download`}>Download</a>{!demo && <> <button className="link" onClick={() => (confirm === d.id ? removeDs(d.id) : setConfirm(d.id))}>{confirm === d.id ? "Confirm delete" : "Delete"}</button></>}</td></tr>)}</tbody></table></div>}</section>
    {!demo && <section className="card"><h2>Remove this product</h2><p>This deletes its runs and history for good. Its folder is moved to products/.removed, so the files are kept.</p><button className="danger" onClick={() => (confirm === "ws" ? removeWs() : setConfirm("ws"))}>{confirm === "ws" ? `Yes, remove ${workspace.name}` : "Remove product"}</button></section>}
  </>;
}

function Upload({ wid, kinds, done }: { wid: string; kinds: Kind[]; done: () => void }) {
  const [file, setFile] = useState<File | null>(null), [peek, setPeek] = useState<Peek | null>(null), [kind, setKind] = useState(""), [map, setMap] = useState<Record<string, string>>({});
  const [err, setErr] = useState<string | null>(null), [ok, setOk] = useState<string | null>(null), [busy, setBusy] = useState(false), input = useRef<HTMLInputElement>(null);
  const reset = () => { setFile(null); setPeek(null); if (input.current) input.current.value = ""; };
  const pick = async (f?: File) => {
    if (!f) return; setErr(null); setOk(null); setPeek(null); setFile(f);
    const form = new FormData(); form.append("file", f);
    try { const p = await api<Peek>("/datasets/inspect", { form }); setPeek(p); const k = p.kind ?? "events"; setKind(k); setMap(p.mappings[k]); } catch (e) { setErr(message(e)); reset(); }
  };
  const save = async () => {
    if (!file) return; setBusy(true); setErr(null);
    const form = new FormData(); form.append("file", file); form.append("kind", kind); form.append("mapping", JSON.stringify(map));
    try { const d = await api<Dataset>(`/workspaces/${wid}/datasets`, { form }); setOk(`Added ${num(d.profile.rows)} rows from ${d.filename}.`); reset(); done(); } catch (e) { setErr(message(e)); } finally { setBusy(false); }
  };
  const fields = kinds.find((k) => k.kind === kind)?.fields ?? [], missing = fields.filter((f) => f.required && !map[f.name]);
  return <section className="card form"><h2>Upload a CSV</h2>
    <label>File<input ref={input} type="file" accept=".csv,.tsv,.txt,text/csv" onChange={(e) => void pick(e.target.files?.[0])} /></label>
    {err && <Alert>{err}</Alert>}{ok && <p role="status">{ok}</p>}
    {peek && <><p>{num(peek.row_count)} rows. {peek.kind ? `The type looks like ${peek.kind}. Check the columns below.` : "The type was not recognised. Choose it and match the columns."}</p>
      <label>Type<select value={kind} onChange={(e) => { setKind(e.target.value); setMap(peek.mappings[e.target.value]); }}>{kinds.map((k) => <option key={k.kind} value={k.kind}>{k.kind}: {ABOUT[k.kind]}</option>)}</select></label>
      <div className="grid3">{fields.map((f) => <label key={f.name}>{f.name.replace("_", " ")}{f.required ? " (required)" : ""}<select value={map[f.name] ?? ""} onChange={(e) => setMap({ ...map, [f.name]: e.target.value })}><option value="">Not in this file</option>{peek.headers.map((h) => <option key={h}>{h}</option>)}</select></label>)}</div>
      <div className="scroll"><table><thead><tr>{peek.headers.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{peek.sample.map((r, i) => <tr key={i}>{peek.headers.map((h) => <td key={h}>{r[h]}</td>)}</tr>)}</tbody></table></div>
      <div className="row"><button type="button" className="primary" disabled={busy || missing.length > 0} onClick={() => void save()}>Add file</button><button type="button" onClick={reset}>Cancel</button>{missing.length > 0 && <span className="muted">Still needed: {missing.map((m) => m.name).join(", ")}</span>}</div></>}
  </section>;
}

function ProductCard({ wid, changed }: { wid: string; changed: () => void }) {
  const { data, error, reload } = useLoad<Product>(`/workspaces/${wid}/product`);
  const [text, setText] = useState<string | null>(null), [note, setNote] = useState<string | null>(null), [err, setErr] = useState<string | null>(null);
  const running = data?.sync.running ?? false, was = useRef(false);
  useEffect(() => {
    if (was.current && !running) changed();
    was.current = running;
    if (!running) return;
    const t = setInterval(reload, 3000);
    return () => clearInterval(t);
  }, [running, reload, changed]);
  const act = async (fn: () => Promise<string>) => { setErr(null); setNote(null); try { setNote(await fn()); reload(); changed(); } catch (e) { setErr(message(e)); } };
  const report = (r: { problems: string[] }, ok: string) => { if (r.problems.length) throw new Error(r.problems.join(". ")); return ok; };
  if (error) return <Alert>{error}</Alert>;
  if (!data) return <Loading />;
  const results = Object.entries(data.sync.results);
  return <section className="card form"><h2>Product context</h2>
    <p className="muted">Goals, definitions and dated findings, stored in <code>{data.folder}/context.md</code>. Claude reads it with every question. {data.findings} dated finding(s) can be cited.</p>
    <label>Context<textarea rows={14} maxLength={30000} value={text ?? data.context} onChange={(e) => setText(e.target.value)} /></label>
    <div className="row"><button className="primary" disabled={text === null || text === data.context} onClick={() => void act(async () => { const r = await api<{ problems: string[] }>(`/workspaces/${wid}/product`, { method: "PUT", json: { context: text } }); setText(null); return report(r, "Context saved."); })}>Save context</button>
      <button onClick={() => void act(async () => report(await api(`/workspaces/${wid}/reload`, { method: "POST" }), "Folder read again."))}>Read folder again</button>
      {data.sync.available && <button disabled={running} onClick={() => void act(async () => { await api(`/workspaces/${wid}/sync`, { method: "POST" }); return ""; })}>{running ? "Updating…" : "Update data from Metabase"}</button>}</div>
    {err && <Alert>{err}</Alert>}{note && <p role="status">{note}</p>}
    {results.length > 0 && <ul className="plain">{results.map(([k, r]) => <li key={k}>{k}: {r.ok ? "updated" : "not updated"} {when(r.at)}. {r.message}</li>)}</ul>}
  </section>;
}
