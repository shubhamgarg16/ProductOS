"use client";
import { useEffect, useRef, useState } from "react";
import { RunView } from "@/components/run";
import { Alert, Head } from "@/components/ui";
import { api, message, type RunSummary } from "@/lib/api";
import { useApp } from "@/lib/state";

const IDEAS = ["What should we build next, and why?", "Why did activation change?", "What do customers complain about, and are rivals ahead there?", "Write a PRD for autosave and retry when a generation fails"];
const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");

export default function Copilot() {
  const { workspace } = useApp();
  return workspace ? <Chat key={workspace.id} wid={workspace.id} /> : null;
}

function Chat({ wid }: { wid: string }) {
  const { status } = useApp();
  const [conv, setConv] = useState<string | null>(null), [items, setItems] = useState<{ id: string; q: string }[]>([]);
  const [q, setQ] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState<string | null>(null);
  const end = useRef<HTMLDivElement>(null), store = `conversation:${wid}`;
  useEffect(() => {
    const saved = localStorage.getItem(store) ?? newId();
    localStorage.setItem(store, saved); setConv(saved);
    api<{ runs: RunSummary[] }>(`/workspaces/${wid}/runs?conversation_id=${saved}&limit=100`).then((r) => setItems(r.runs.reverse().map((x) => ({ id: x.id, q: x.question }))), (e) => setErr(message(e)));
  }, [wid, store]);
  const ask = async (question: string) => {
    if (!conv || question.trim().length < 3) return;
    setBusy(true); setErr(null);
    try {
      const r = await api<{ id: string }>(`/workspaces/${wid}/runs`, { json: { agent: "copilot", question, conversation_id: conv } });
      setItems((x) => [...x, { id: r.id, q: question }]); setQ("");
      setTimeout(() => end.current?.previousElementSibling?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (e) { setErr(message(e)); } finally { setBusy(false); }
  };
  const fresh = () => { const id = newId(); localStorage.setItem(store, id); setConv(id); setItems([]); };
  return <>
    <Head title="Copilot" sub="Ask a product question. The copilot picks the specialists, runs them, and combines what they find.">{items.length > 0 && <button onClick={fresh}>New conversation</button>}</Head>
    {items.map((i) => <section key={i.id} className="turn"><h2 className="ask">{i.q}</h2><RunView id={i.id} compact /></section>)}<div ref={end} />
    {err && <Alert>{err}</Alert>}
    {!items.length && <div className="ideas">{IDEAS.map((x) => <button key={x} disabled={busy} onClick={() => void ask(x)}>{x}</button>)}</div>}
    <form className="composer" onSubmit={(e) => { e.preventDefault(); void ask(q); }}>
      <label><span className="sr">Your question</span><textarea rows={2} maxLength={4000} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask about metrics, customers, competitors, the roadmap or a spec"
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void ask(q); } }} /></label>
      <button className="primary" disabled={busy || q.trim().length < 3}>Ask</button>
    </form>
    {status?.mode === "demo" && <p className="muted">Demo mode picks specialists by keyword and does not remember earlier questions. Claude mode does both properly.</p>}
  </>;
}
