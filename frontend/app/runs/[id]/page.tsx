"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { RunView } from "@/components/run";
import { Head } from "@/components/ui";
import { useRun } from "@/lib/state";

export default function RunPage() {
  const { id } = useParams<{ id: string }>(), { run } = useRun(id);
  return <><Head title={run?.question ?? "Run"}><Link className="button" href={run?.parent_id ? `/runs/${run.parent_id}` : "/history"}>{run?.parent_id ? "Back to the copilot run" : "All runs"}</Link></Head><RunView id={id} /></>;
}
