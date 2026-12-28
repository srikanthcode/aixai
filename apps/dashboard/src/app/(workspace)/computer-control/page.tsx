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

export default function ComputerControlCenterPage() {
  const [sessions, setSessions] = useState<ComputerSession[]>([]);
  const [objective, setObjective] = useState("");
  const [url, setUrl] = useState("https://example.com");

  async function refresh() {
    const list = await apiGet<ComputerSession[]>("/v1/computer-use/sessions").catch(() => []);
    setSessions(list);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function createSession() {
    if (!objective.trim()) return;
    const s = await apiPost<ComputerSession>("/v1/computer-use/sessions", {
      owner_employee: "emp-03",
      objective,
      execution_mode: "semantic_browser",
    });
    if (url.trim()) {
      await apiPost(`/v1/computer-use/sessions/${s.session_id}/action`, { action: "browser.navigate", url });
    }
    setObjective("");
    refresh();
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
          <p className="text-xs text-zinc-400">Live browser & computer-use sessions with Founder Manual Takeover.</p>
        </div>

        <div className="rounded-lg border border-zinc-800 p-4 space-y-3">
          <input
            value={objective}
            onChange={(e) => setObjective(e.target.value)}
            placeholder="Objective (e.g., Inspect competitor pricing page)"
            className="w-full rounded border border-zinc-800 bg-transparent p-2 text-sm"
          />
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Target URL (https://...)"
            className="w-full rounded border border-zinc-800 bg-transparent p-2 text-sm"
          />
          <button onClick={createSession} className="rounded bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
            Start Isolated Computer Session
          </button>
        </div>

        <div className="space-y-3">
          {sessions.map((s) => (
            <div key={s.session_id} className="rounded-lg border border-zinc-800 p-4 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-sm font-semibold">{s.session_id} — {s.objective}</div>
                <div className="text-xs text-zinc-400">
                  Owner: {s.owner_employee} • Mode: {s.execution_mode} • State: {s.state} • Steps: {s.steps_executed}
                </div>
              </div>
              <div className="flex gap-2">
                <button onClick={() => takeover(s.session_id)} className="rounded border border-zinc-700 px-3 py-1.5 text-xs">
                  Take Manual Control
                </button>
                <button onClick={() => returnControl(s.session_id)} className="rounded bg-emerald-600 px-3 py-1.5 text-xs text-white">
                  Return Control to AI
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
