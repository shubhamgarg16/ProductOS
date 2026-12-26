"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useApp } from "@/lib/state";
import type { Origin } from "@/lib/api";

const NAV = [["/", "Dashboard"], ["/copilot", "Copilot"], ["/agents", "Agents"], ["/data", "Data"], ["/history", "History"], ["/approvals", "Approvals"], ["/settings", "Settings"]];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname(), { workspaces, workspace, status, error, select, refresh } = useApp();
  return (
    <div className="shell">
      <a className="skip" href="#main">Skip to content</a>
      <aside>
        <Link href="/" className="brand">ProductOS</Link>
        <nav aria-label="Main">{NAV.map(([href, name]) => {
          const on = href === "/" ? path === "/" : path.startsWith(href) || (href === "/history" && path.startsWith("/runs"));
          return <Link key={href} href={href} aria-current={on ? "page" : undefined}>{name}</Link>;
        })}</nav>
        <div className="foot">
          {workspaces.length > 0 && <label>Product<select value={workspace?.id ?? ""} onChange={(e) => select(e.target.value)}>{workspaces.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select></label>}
          {status && <Link href="/settings" className="mode">{status.mode === "demo" ? "Demo mode: no AI model" : status.on_plan ? "Claude: using your plan" : `Claude: ${status.model}`}</Link>}
        </div>
      </aside>
      <main id="main">
        {error && <Alert>{error} <button className="link" onClick={() => void refresh()}>Try again</button></Alert>}
        {workspace && <Provenance origin={workspace.origin} />}
        {children}
      </main>
    </div>
  );
}

export function Provenance({ origin }: { origin: Origin }) {
  return origin === "demo"
    ? <p className="prov demo"><b>Demo data</b> Every number for this product is invented.</p>
    : <p className="prov"><b>Your data</b> Numbers come from this product’s files on this computer.</p>;
}

export const Alert = ({ children, kind = "bad" }: { children: React.ReactNode; kind?: "bad" | "note" }) => <div className={`alert ${kind}`} role={kind === "bad" ? "alert" : undefined}>{children}</div>;
export const Head = ({ title, sub, children }: { title: string; sub?: string; children?: React.ReactNode }) => <header className="head"><div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>{children && <div className="row">{children}</div>}</header>;
export const Loading = () => <p className="muted" role="status">Loading…</p>;
const LABEL: Record<string, string> = { queued: "Waiting", running: "Running", succeeded: "Done", failed: "Failed", pending: "Needs your decision", executing: "Sending", done: "Sent", rejected: "Rejected" };
export const StatusTag = ({ s }: { s: string }) => <span className={`tag s-${s}`}>{LABEL[s] ?? s}</span>;
