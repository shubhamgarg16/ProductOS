"use client";
import Link from "next/link";
import { useState } from "react";
import { api, message, NAMES, num, pct, when, type Basis, type Charts, type Evidence, type Output, type Run } from "@/lib/api";
import { useRun } from "@/lib/state";
import { BarList } from "./charts";
import { Alert, Loading, StatusTag } from "./ui";

const BASIS: Record<Basis, string> = { measured: "Measured: stated by the cited data", inferred: "Inferred: a conclusion drawn from the cited data", assumption: "Assumption: nobody has checked this" };

function Cited({ c, evidence, children }: { c: { basis: Basis; evidence_ids: string[]; agent?: string }; evidence: Evidence[]; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const list = evidence.filter((e) => c.evidence_ids.includes(e.id));
  return (
    <li className="claim">
      <div>{children}</div>
      <div className="meta">
        <span className={`tag b-${c.basis}`} title={BASIS[c.basis]}>{c.basis}</span>{c.agent && <span className="tag">{NAMES[c.agent]}</span>}
        {list.length > 0 && <button className="link" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Hide" : "Show"} evidence ({list.length})</button>}
      </div>
      {open && <EvidenceTable rows={list} />}
    </li>
  );
}

export function EvidenceTable({ rows }: { rows: Evidence[] }) {
  return <div className="scroll"><table><thead><tr><th>Fact</th><th>Value</th><th>How it was worked out</th><th>Source</th></tr></thead>
    <tbody>{rows.map((e) => <tr key={e.id}><td>{e.label}</td><td>{e.display}</td><td>{e.method}</td>
      <td>{e.origin === "web" && /^https?:\/\//.test(e.source) ? <a href={e.source} target="_blank" rel="noreferrer noopener">{new URL(e.source).hostname}</a> : e.source}{e.origin === "demo" && " (invented)"}</td></tr>)}</tbody></table></div>;
}

/* eslint-disable @typescript-eslint/no-explicit-any */
const Section = ({ title, children }: { title: string; children: React.ReactNode }) => <section className="card"><h2>{title}</h2>{children}</section>;
const Plain = ({ items }: { items: string[] }) => <ul className="plain">{items.map((x, i) => <li key={i}>{x}</li>)}</ul>;

function Claims({ items, evidence }: { items: any[]; evidence: Evidence[] }) {
  return <ul className="claims">{items.map((c, i) => {
    const lead = c.item ?? c.theme ?? c.title, body = c.text ?? c.reason ?? c.problem ?? c.why, tag = c.verdict ?? c.severity ?? c.timing;
    return <Cited key={i} c={c} evidence={evidence}>{lead && <b>{lead}</b>}{tag && <span className="tag">{tag}</span>} {body}{c.how_to_check && <p className="muted">How to check: {c.how_to_check}</p>}</Cited>;
  })}</ul>;
}

// Also the order on the page. PostgreSQL does not keep the order of JSON keys.
const TITLES: Record<string, string> = { key_points: "Key points", pain_points: "Pain points, most widespread first", decisions: "Roadmap decisions", unmet_needs: "Problems with no roadmap item", gaps: "Where rivals are ahead",
  advantages: "Where we are ahead", findings: "Findings", recommendations: "Recommendations", opportunities: "Opportunities", next_steps: "Next steps", risks: "Risks" };
const Table = ({ head, rows }: { head: string[]; rows: React.ReactNode[][] }) => <div className="scroll"><table><thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table></div>;

function Prd({ o, evidence }: { o: Output; evidence: Evidence[] }) {
  return <>
    <Section title="Problem"><Claims items={o.problem} evidence={evidence} /></Section>
    <Section title="Users"><Plain items={o.users} /></Section>
    <Section title="Goals"><Table head={["Measure", "Now", "Target", "When", "Basis"]} rows={o.goals.map((g: any) => [g.metric, g.baseline, g.target, g.timeframe, g.basis])} />
      <h3>Must not get worse</h3><Plain items={o.guardrails} /></Section>
    <Section title="Not included"><Plain items={o.non_goals} /></Section>
    <Section title="User stories"><Plain items={o.user_stories} /></Section>
    <Section title="Requirements"><Table head={["ID", "Priority", "Requirement", "Done when"]} rows={o.requirements.map((r: any) => [r.id, r.priority, r.requirement, r.acceptance])} /></Section>
    <Section title="Edge cases"><Table head={["Situation", "What happens"]} rows={o.edge_cases.map((e: any) => [e.situation, e.behaviour])} /></Section>
    <Section title="Technical notes"><Plain items={o.technical_notes} /></Section>
    <Section title="Tracking"><Table head={["Event", "Fires when", "Properties"]} rows={o.events.map((e: any) => [<code key="n">{e.name}</code>, e.fires_when, e.properties.join(", ")])} /></Section>
    <Section title="Rollout"><Plain items={o.rollout} /></Section>
    <Section title="Risks and open questions"><Plain items={[...o.risks, ...o.open_questions]} /></Section>
  </>;
}

function RunCharts({ c }: { c: Charts }) {
  const mark: Record<string, string> = { "2": "Yes", "1": "Partly", "0": "No" };
  return <>
    {!!c.themes?.length && <BarList title="Customers with a negative message, by theme" sub="Each customer is counted once per theme" points={c.themes.map((t) => ({ label: t.name, value: t.negative_customers, note: `${t.mentions} messages from ${t.customers}` }))} />}
    {!!c.roadmap?.length && <section className="card"><h2>RICE scores</h2><Table head={["Rank", "Item", "Reach", "Impact", "Confidence", "Effort (weeks)", "Score", "Fits"]}
      rows={c.roadmap.map((r) => [r.rank, r.item, num(r.reach), r.impact, pct(r.confidence, 0), r.effort, num(r.rice), r.fits === null ? "No capacity set" : r.fits ? "Yes" : "No"])} /></section>}
    {c.comparison && <section className="card"><h2>Feature comparison</h2><Table head={["Feature", c.comparison.us ?? "Us", ...c.comparison.rivals, "Position"]}
      rows={c.comparison.features.map((f) => [f.feature, mark[String(f.ours)] ?? "?", ...c.comparison!.rivals.map((r) => mark[String(f.rivals[r])] ?? "?"), f.position ?? "mixed"])} /></section>}
    {!!c.features?.length && <BarList title="Feature adoption" sub="Share of active users, last 28 days" points={c.features.map((f) => ({ label: f.feature, value: f.share, note: `${f.users} users` }))} format={(x) => pct(x)} />}
  </>;
}

const STEP: Record<string, string> = { gather: "Compute facts from the data", write: "Write the answer", validate: "Check every claim against the evidence", route: "Choose specialists", answer: "Combine the findings" };

export function Progress({ run }: { run: Run }) {
  if (run.agent !== "copilot") return <ol className="steps">{run.steps.map((s, i) => <li key={i} className={s.status}><b>{STEP[s.node] ?? s.node}</b><span>{s.detail || "Working…"}</span></li>)}</ol>;
  const route = run.steps.find((s) => s.node === "route"), answer = run.steps.find((s) => s.node === "answer");
  const col = (ids: string[]) => run.children.filter((c) => ids.includes(c.agent));
  const first = col(["analytics", "customer", "competitive"]), then = col(["strategy", "prd"]);
  const Group = ({ title, runs }: { title: string; runs: typeof first }) => runs.length ? <div><h3>{title}</h3>{runs.map((c) => <Link key={c.id} href={`/runs/${c.id}`} className={`node ${c.status}`}><b>{NAMES[c.agent]}</b><StatusTag s={c.status} /></Link>)}</div> : null;
  return <div className="flow" aria-label="How the agents worked together">
    <div><h3>1. Choose</h3><div className={`node ${route?.status ?? ""}`}><b>Copilot</b><span>{route?.detail || "Choosing specialists…"}</span></div></div>
    <Group title="2. Analyse, in parallel" runs={first} />
    <Group title={first.length ? "3. Build on those findings" : "2. Build"} runs={then} />
    {answer && <div><h3>Combine</h3><div className={`node ${answer.status}`}><b>Copilot</b><span>{answer.detail || "Combining…"}</span></div></div>}
  </div>;
}

function Issue({ run, reload }: { run: Run; reload: () => void }) {
  const [open, setOpen] = useState(false), [repo, setRepo] = useState(""), [err, setErr] = useState<string | null>(null), [busy, setBusy] = useState(false);
  const waiting = run.actions.filter((a) => a.status === "pending").length;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await api(`/runs/${run.id}/actions`, { json: { kind: "github_issue", repo } }); setOpen(false); reload(); } catch (x) { setErr(message(x)); } finally { setBusy(false); }
  };
  return <>
    <button onClick={() => setOpen(!open)} aria-expanded={open}>Draft a GitHub issue</button>
    {waiting > 0 && <Link href="/approvals">{waiting} waiting for approval</Link>}
    {open && <form className="inline" onSubmit={submit}><label>Repository<input required value={repo} onChange={(e) => setRepo(e.target.value)} placeholder="owner/name" /></label><button className="primary" disabled={busy}>Save for approval</button>
      <span className="muted">Nothing is sent until you approve it.</span>{err && <Alert>{err}</Alert>}</form>}
  </>;
}

export function RunView({ id, compact = false }: { id: string; compact?: boolean }) {
  const { run, error, reload } = useRun(id);
  if (!run) return error ? <Alert>{error}</Alert> : <Loading />;
  const o = run.output, busy = run.status === "queued" || run.status === "running";
  return (
    <article className="run" aria-busy={busy}>
      <div className="row meta"><StatusTag s={run.status} /><span>{NAMES[run.agent]}</span><span>{when(run.created_at)}</span>
        <span className="tag">{run.data_origin === "demo" ? "Demo data" : "Your data"}</span><span className="tag">{run.mode === "demo" ? "Fixed rules, no AI" : run.model ?? "Claude"}</span>
        {run.cost_usd != null && <span>about ${run.cost_usd.toFixed(3)}</span>}{compact && <Link href={`/runs/${run.id}`}>Open full record</Link>}</div>
      {(run.agent === "copilot" || busy || !compact) && <Progress run={run} />}
      <div aria-live="polite">{busy && <p className="muted">Working…</p>}{run.error && <Alert>{run.error} {/file\. Add|file\. Add one/.test(run.error) && <Link href="/data">Go to Data</Link>}</Alert>}</div>
      {o && <>
        <section className="answer">{o.title && <h2>{o.title}</h2>}<p>{o.summary}</p></section>
        <div className="row"><a className="button" href={`/api/runs/${run.id}/export?format=md`}>Download Markdown</a><a className="button" href={`/api/runs/${run.id}/export?format=json`}>Download JSON</a><Issue run={run} reload={reload} /></div>
        {run.agent === "prd" ? <Prd o={o} evidence={run.evidence} /> : Object.keys(TITLES).filter((k) => o[k]?.length).map((k) =>
          <Section key={k} title={TITLES[k]}>{typeof o[k][0] === "string" ? <Plain items={o[k]} /> : <Claims items={o[k]} evidence={run.evidence} />}</Section>)}
        <RunCharts c={run.charts} />
        {o.assumptions.length > 0 && <Section title="Assumptions"><Plain items={o.assumptions} /></Section>}
        {o.data_gaps.length > 0 && <Section title="What the data cannot answer"><Plain items={o.data_gaps} /></Section>}
        {run.warnings.length > 0 && <Alert kind="note"><Plain items={run.warnings} /></Alert>}
        {run.evidence.length > 0 && <details className="card"><summary>All evidence ({run.evidence.length})</summary><EvidenceTable rows={run.evidence} /></details>}
      </>}
    </article>
  );
}

export function RunTable({ runs }: { runs: Run[] | import("@/lib/api").RunSummary[] }) {
  if (!runs.length) return <p className="muted">No runs yet.</p>;
  return <Table head={["Question", "Agent", "Status", "Mode", "Started"]} rows={runs.map((r) => [<Link key="q" href={`/runs/${r.id}`}>{r.question.length > 90 ? `${r.question.slice(0, 90)}…` : r.question}</Link>, NAMES[r.agent], <StatusTag key="s" s={r.status} />, r.mode === "demo" ? "Fixed rules" : "Claude", when(r.created_at)])} />;
}
