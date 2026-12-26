"use client";
import Link from "next/link";
import { Head } from "@/components/ui";
import { useApp } from "@/lib/state";

export default function Agents() {
  const { agents } = useApp();
  return <><Head title="Agents" sub="Five specialists. Each one computes facts from your files, writes an answer, then checks it against those facts." />
    <div className="grid2">{agents.map((a) => <Link key={a.id} href={`/agents/${a.id}`} className="card pick"><h2>{a.name}</h2><p>{a.description}</p><p className="muted">Needs: {a.needs}</p></Link>)}</div></>;
}
