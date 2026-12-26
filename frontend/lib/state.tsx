"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, message, type Agent, type Run, type Status, type Workspace } from "./api";

type State = { workspaces: Workspace[]; workspace: Workspace | null; status: Status | null; agents: Agent[]; error: string | null; select: (id: string) => void; refresh: () => Promise<void> };
const Ctx = createContext<State | null>(null);

export function useApp() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useApp needs AppProvider");
  return s;
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [data, set] = useState<{ workspaces: Workspace[]; status: Status | null; agents: Agent[] }>({ workspaces: [], status: null, agents: [] });
  const [id, setId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(async () => {
    try {
      const [workspaces, status, agents] = await Promise.all([api<Workspace[]>("/workspaces"), api<Status>("/status"), api<Agent[]>("/agents")]);
      set({ workspaces, status, agents });
      setError(null);
    } catch (e) { setError(message(e)); }
  }, []);
  useEffect(() => { setId(localStorage.getItem("workspace")); void refresh(); }, [refresh]);
  const select = (v: string) => { localStorage.setItem("workspace", v); setId(v); };
  const workspace = data.workspaces.find((w) => w.id === id) ?? data.workspaces[0] ?? null;
  return <Ctx.Provider value={{ ...data, workspace, error, select, refresh }}>{children}</Ctx.Provider>;
}

/** Loads data, and loads it again when `path` changes. Late answers for an old path are ignored. */
export function useLoad<T>(path: string | null) {
  const [s, set] = useState<{ path: string | null; data: T | null; error: string | null }>({ path: null, data: null, error: null });
  const [n, bump] = useState(0);
  useEffect(() => {
    if (!path) return;
    let live = true;
    api<T>(path).then((data) => live && set({ path, data, error: null }), (e) => live && set({ path, data: null, error: message(e) }));
    return () => { live = false; };
  }, [path, n]);
  const fresh = s.path === path;
  return { data: fresh ? s.data : null, error: fresh ? s.error : null, reload: useCallback(() => bump((x) => x + 1), []) };
}

/** Follows a run until it finishes. */
export function useRun(id: string | null) {
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [n, bump] = useState(0);
  useEffect(() => {
    if (!id) return;
    let live = true, timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const r = await api<Run>(`/runs/${id}`);
        if (!live) return;
        setRun(r); setError(null);
        if (r.status === "queued" || r.status === "running") timer = setTimeout(tick, 600);
      } catch (e) { if (live) { setError(message(e)); timer = setTimeout(tick, 3000); } }
    };
    void tick();
    return () => { live = false; clearTimeout(timer); };
  }, [id, n]);
  return { run: run?.id === id ? run : null, error, reload: () => bump((x) => x + 1) };
}
