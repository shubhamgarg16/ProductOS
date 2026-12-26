export type Origin = "demo" | "uploaded";
export type Basis = "measured" | "inferred" | "assumption";
export type AgentId = "strategy" | "analytics" | "customer" | "prd" | "competitive";
export type Workspace = { id: string; slug: string | null; name: string; origin: Origin; description: string };
export type Product = { folder: string; context: string; findings: number; sync: { available: boolean; queries: string[]; running: boolean; results: Record<string, { ok: boolean; at: string; message: string }> } };
export type Agent = { id: AgentId; name: string; description: string; needs: string; example: string };
export type Status = { mode: "demo" | "live"; on_plan: boolean; claude_code_found: boolean | null; model: string | null; anthropic_key_set: boolean; github_token_set: boolean; spent_today_usd: number; daily_limit_usd: number; max_upload_mb: number };
export type Evidence = { id: string; label: string; value: number | null; display: string; method: string; source: string; origin: Origin | "web" };
export type Dataset = { id: string; kind: string; filename: string; mapping: Record<string, string>; active: boolean; created_at: string;
  profile: { rows: number; rejected: Record<string, number>; first_date: string | null; last_date: string | null; users: number | null } };
export type RunSummary = { id: string; parent_id: string | null; conversation_id: string | null; agent: AgentId | "copilot"; status: "queued" | "running" | "succeeded" | "failed";
  question: string; options: Record<string, unknown>; mode: "demo" | "live"; data_origin: Origin; error: string | null; model: string | null; input_tokens: number; output_tokens: number;
  cost_usd: number | null; created_at: string; finished_at: string | null; summary: string | null };
export type Action = { id: string; run_id: string; kind: string; payload: { repo: string; title: string; body: string };
  status: "pending" | "executing" | "done" | "failed" | "rejected"; result: { url?: string; error?: string } | null; created_at: string };
export type Step = { node: string; status: "running" | "succeeded" | "failed"; detail: string; started_at: string; finished_at: string | null };
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Output = Record<string, any> & { summary: string; assumptions: string[]; data_gaps: string[] };
export type Run = RunSummary & { output: Output | null; evidence: Evidence[]; charts: Charts & { route?: { agents: AgentId[]; reason: string } }; warnings: string[]; children: RunSummary[]; steps: Step[]; actions: Action[] };
export type Theme = { key: string; name: string; mentions: number; customers: number; negative_customers: number; top_customer_share: number };
export type RoadmapItem = { item: string; theme: string | null; reach: number; impact: number; confidence: number; effort: number; rice: number; rank: number; fits: boolean | null };
export type Comparison = { us: string | null; rivals: string[]; features: { feature: string; ours: number | null; rivals: Record<string, number | null>; position: string | null }[] };
export type Charts = {
  activity?: { date: string; dau: number }[]; activation?: { week: string; users: number; rate: number; partial: boolean }[];
  retention?: { week: number; users: number; retained: number; rate: number | null }[]; cohorts?: { cohort: string; users: number; rates: Record<string, number | null> }[];
  features?: { feature: string; users: number; share: number; previous_share: number | null; repeat_share: number }[];
  revenue?: { month: string; revenue: number; orders: number; payers: number; partial: boolean }[];
  themes?: Theme[]; tone?: Record<string, number>; roadmap?: RoadmapItem[]; comparison?: Comparison;
};
export type Overview = { workspace: Workspace; metrics: Evidence[]; charts: Charts; gaps: string[]; themes: Theme[]; roadmap: RoadmapItem[] };

export async function api<T>(path: string, init?: { method?: string; json?: unknown; form?: FormData }): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method: init?.method ?? (init?.json || init?.form ? "POST" : "GET"),
      headers: init?.json ? { "Content-Type": "application/json" } : undefined,
      body: init?.form ?? (init?.json ? JSON.stringify(init.json) : undefined), cache: "no-store",
    });
  } catch {
    throw new Error("Could not reach the server. Check that ProductOS is running.");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const d = body?.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map((x: { msg: string }) => x.msg.replace(/^Value error, /, "")).join(". ")
      : res.status >= 500 ? "The API server did not answer. Check that the backend is running." : `Request failed (${res.status})`);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const message = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong");
export const when = (s: string) => new Date(s).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
export const pct = (x: number | null | undefined, d = 1) => (x == null ? "–" : `${(x * 100).toFixed(d)}%`);
export const num = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2 });
export const NAMES: Record<string, string> = { copilot: "Copilot", strategy: "Product Strategy", analytics: "Product Analytics", customer: "Customer Intelligence", prd: "PRD Writer", competitive: "Competitive Intelligence" };
