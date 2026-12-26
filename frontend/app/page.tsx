"use client";
import Link from "next/link";
import { BarList, ColumnChart, LineChart } from "@/components/charts";
import { RunTable } from "@/components/run";
import { Alert, Head, Loading } from "@/components/ui";
import { num, pct, type Overview, type RunSummary } from "@/lib/api";
import { useApp, useLoad } from "@/lib/state";

const TILES: [string, string, string?][] = [["dau", "Daily active users", "dau_previous"], ["mau", "Monthly active users", "mau_previous"], ["activation_recent", "Activation, latest 4 weeks", "activation_before"], ["activation", "Activation, all sign-ups"],
  ["retention_w4", "Active in week 4"], ["revenue", "Revenue after refunds"], ["order_median", "Median payment"]];

export default function Dashboard() {
  const { workspace } = useApp();
  const { data: o, error } = useLoad<Overview>(workspace && `/workspaces/${workspace.id}/overview`);
  const { data: h } = useLoad<{ runs: RunSummary[] }>(workspace && `/workspaces/${workspace.id}/runs?limit=5`);
  if (error) return <Alert>{error}</Alert>;
  if (!o || !workspace) return <Loading />;
  const m = Object.fromEntries(o.metrics.map((e) => [e.id.replace("analytics.", ""), e])), c = o.charts;
  const empty = !o.metrics.length && !o.themes.length && !o.roadmap.length;
  const ret = c.retention?.filter((r) => r.rate != null) ?? [];
  return <>
    <Head title={workspace.name} sub={workspace.description || undefined}><Link className="button primary" href="/copilot">Ask the copilot</Link></Head>
    {empty && <section className="card"><h2>Add your first file</h2><p>Upload a CSV of events, revenue, feedback, roadmap items or competitors to see metrics here.</p><Link className="button primary" href="/data">Upload a CSV</Link></section>}
    <div className="tiles">{TILES.filter(([k]) => m[k] && !(k === "activation" && m.activation_recent)).map(([k, name, prev]) => <div className="card tile" key={k} title={m[k].method}><span>{name}</span><strong>{m[k].display}</strong>{prev && m[prev] && <small>{m[prev].display} in the period before</small>}</div>)}</div>
    <div className="grid2">
      {!!c.activity?.length && <LineChart title="Daily active users" sub="Users who did something of value that day" points={c.activity.map((d) => ({ label: d.date, value: d.dau }))} />}
      {!!c.activation?.length && <ColumnChart title="Activation by sign-up week" sub="Value action within 7 days. Pale columns are part weeks" format={(x) => pct(x, 0)} points={c.activation.map((w) => ({ label: w.week.slice(5), value: w.rate, faded: w.partial, note: `${w.users} sign-ups${w.partial ? ", part week" : ""}` }))} />}
      {ret.length > 0 && <BarList title="Retention" sub="Users active in that week after joining" format={(x) => pct(x)} points={ret.map((r) => ({ label: `Week ${r.week}`, value: r.rate!, note: `${r.retained} of ${r.users} users` }))} />}
      {!!c.features?.length && <BarList title="Feature adoption" sub="Share of active users, last 28 days" format={(x) => pct(x)} points={c.features.slice(0, 8).map((f) => ({ label: f.feature, value: f.share, note: `${f.users} users` }))} />}
      {!!c.revenue?.length && <ColumnChart title="Revenue by month" sub="Before refunds. Pale columns are part months" points={c.revenue.map((r) => ({ label: r.month, value: r.revenue, faded: r.partial, note: `${r.orders} payments from ${r.payers} payers${r.partial ? ", part month" : ""}` }))} />}
      {o.themes.length > 0 && <BarList title="What customers raise negatively" sub="Number of customers, by theme" points={o.themes.slice(0, 8).map((t) => ({ label: t.name, value: t.negative_customers, note: `${t.mentions} messages` }))} />}
    </div>
    {!!c.cohorts?.length && <section className="card"><h2>Retention by sign-up month</h2><div className="scroll"><table><thead><tr><th>Joined</th><th>Users</th><th>Week 1</th><th>Week 2</th><th>Week 4</th><th>Week 8</th></tr></thead>
      <tbody>{c.cohorts.map((r) => <tr key={r.cohort}><td>{r.cohort}</td><td>{num(r.users)}</td>{["1", "2", "4", "8"].map((w) => <td key={w}>{r.rates[w] == null ? "Too early" : pct(r.rates[w])}</td>)}</tr>)}</tbody></table></div></section>}
    {o.gaps.length > 0 && <Alert kind="note"><b>Not in the data</b><ul className="plain">{o.gaps.map((g) => <li key={g}>{g}</li>)}</ul></Alert>}
    <section className="card"><h2>Recent runs</h2>{h ? <RunTable runs={h.runs} /> : <Loading />}</section>
  </>;
}
