"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

interface ComputerSession {
  session_id: string;
  owner_employee: string;
  objective: string;
  state: string;
  execution_mode: string;
  steps_executed: number;
}

interface StepAction {
  action: string;
  result: Record<string, unknown>;
}

interface StepRecord {
  plan?: string;
  verify?: string;
  actions?: StepAction[];
}

interface AgentRunResult {
  status: string;
  verified: boolean;
  duration_ms: number;
  model_used?: string | null;
  reason?: string;
  steps: StepRecord[];
}

const OBJECTIVE_EXAMPLES = [
  "Open the site, fill the form, and submit it",
  "Inspect the pricing page and verify the plan names",
  "Check the portal and confirm the deployment status",
];

export default function ComputerControlCenterPage() {
  const [sessions, setSessions] = useState<ComputerSession[]>([]);
  const [objective, setObjective] = useState("");
  const [url, setUrl] = useState("https://example.com");
  const [owner, setOwner] = useState("emp-03");
  const [runningId, setRunningId] = useState("");
  const [results, setResults] = useState<Record<string, AgentRunResult>>({});
  const [error, setError] = useState("");

  async function refresh() {
    const list = await apiGet<ComputerSession[]>("/v1/computer-use/sessions").catch(() => []);
    setSessions(list);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function createSession(runAfter: boolean) {
    if (!objective.trim()) return;
    setError("");
    try {
      const s = await apiPost<ComputerSession>("/v1/computer-use/sessions", {
        owner_employee: owner,
        objective,
        execution_mode: "semantic_browser",
        max_steps: 8,
      });
      if (url.trim()) {
        await apiPost(`/v1/computer-use/sessions/${s.session_id}/action`, { action: "browser.navigate", url });
      }
      setObjective("");
      await refresh();
      if (runAfter) await runSession(s.session_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  async function runSession(id: string) {
    setRunningId(id);
    setError("");
    try {
      const res = await apiPost<AgentRunResult>(`/v1/computer-use/sessions/${id}/run`, { max_steps: 8 });
      setResults((prev) => ({ ...prev, [id]: res }));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRunningId("");
      refresh();
    }
  }

  async function takeover(id: string) {
    await apiPost(`/v1/computer-use/sessions/${id}/takeover`, {});
    refresh();
  }

  async function returnControl(id: string) {
    await apiPost(`/v1/computer-use/sessions/${id}/return-control`, {});
    refresh();
  }

  return (
    <AppShell>
      <div className="space-y-6 max-w-6xl">
        <div>
          <h1 className="text-xl font-semibold">Computer Control Center</h1>
          <p className="text-xs text-zinc-400">
            Live browser & computer-use sessions. AI employees execute real browser, terminal and workspace actions under founder control.
          </p>
        </div>

        <div className="rounded-lg border border-zinc-800 p-4 space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-[150px_1fr] gap-2">
            <input
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
              placeholder="Employee ID"
              className="rounded border border-zinc-800 bg-transparent p-2 text-sm"
            />
            <input
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="Target URL (https://...)"
              className="rounded border border-zinc-800 bg-transparent p-2 text-sm"
            />
          </div>
          <textarea
            value={objective}
            onChange={(e) => setObjective(e.target.value)}
            rows={2}
            placeholder="Objective (e.g., Fill the customer form and submit it)"
            className="w-full rounded border border-zinc-800 bg-transparent p-2 text-sm"
          />
          <div className="flex flex-wrap gap-1.5">
            {OBJECTIVE_EXAMPLES.map((ex) => (
              <button
                key={ex}
                onClick={() => setObjective(ex)}
                className="rounded-full border border-zinc-700 px-2.5 py-1 text-[11px] text-zinc-300 hover:bg-zinc-800"
              >
                {ex}
              </button>
            ))}
          </div>
          {error && <div className="text-xs text-red-400">{error}</div>}
          <div className="flex gap-2">
            <button onClick={() => createSession(false)} className="rounded border border-zinc-700 px-4 py-2 text-xs font-semibold">
              Start Session
            </button>
            <button onClick={() => createSession(true)} className="rounded bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
              Start &amp; Run Objective
            </button>
          </div>
        </div>

        <div className="space-y-3">
          {sessions.length === 0 && <div className="text-xs text-zinc-500">No computer-use sessions yet.</div>}
          {sessions.map((s) => {
            const res = results[s.session_id];
            return (
              <div key={s.session_id} className="rounded-lg border border-zinc-800 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <div className="text-sm font-semibold">{s.session_id} — {s.objective}</div>
                    <div className="text-xs text-zinc-400">
                      Owner: {s.owner_employee} · Mode: {s.execution_mode} · State: {s.state} · Steps: {s.steps_executed}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => runSession(s.session_id)}
                      disabled={runningId === s.session_id}
                      className="rounded bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-40"
                    >
                      {runningId === s.session_id ? "Running…" : "Run Objective"}
                    </button>
                    <button onClick={() => takeover(s.session_id)} className="rounded border border-zinc-700 px-3 py-1.5 text-xs">
                      Take Manual Control
                    </button>
                    <button onClick={() => returnControl(s.session_id)} className="rounded bg-emerald-600 px-3 py-1.5 text-xs text-white">
                      Return Control to AI
                    </button>
                  </div>
                </div>
                {res && (
                  <div className="rounded-md border border-zinc-800 bg-zinc-950/60 p-3 space-y-2 text-xs">
                    <div className="flex flex-wrap gap-2 items-center">
                      <span className="font-semibold">Run Result:</span>
                      <span className={res.verified ? "text-emerald-400" : "text-amber-400"}>{res.status}</span>
                      <span className="text-zinc-500">verified={String(res.verified)}</span>
                      <span className="text-zinc-500">{res.duration_ms}ms</span>
                      {res.model_used && <span className="text-zinc-500">model={res.model_used}</span>}
                      {res.reason && <span className="text-red-400">{res.reason}</span>}
                    </div>
                    <div className="space-y-1 max-h-48 overflow-auto">
                      {res.steps.map((st, i) => (
                        <div key={i} className="text-zinc-300">
                          <span className="text-zinc-500">#{i + 1}</span> {st.plan || "step"}
                          {(st.actions || []).map((a, j) => (
                            <span key={j} className={a.result?.ok ? "ml-2 text-emerald-400" : "ml-2 text-red-400"}>
                              {a.action}:{a.result?.ok ? "ok" : String(a.result?.error || a.result?.reason || "failed")}
                            </span>
                          ))}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </AppShell>
  );
}
