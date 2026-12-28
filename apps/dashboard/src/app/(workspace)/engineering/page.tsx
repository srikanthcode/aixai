"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

export default function EngineeringPage() {
  const [status, setStatus] = useState<unknown>(null);
  const [prompt, setPrompt] = useState("");
  const [out, setOut] = useState<unknown>(null);
  useEffect(() => { apiGet("/v1/worker/status").then(setStatus).catch(() => {}); }, []);
  async function run() {
    setOut(await apiPost("/v1/worker/opencode", { prompt }));
  }
  return (
    <AppShell>
      <div className="space-y-4 max-w-4xl">
        <h1 className="text-xl font-semibold">OpenCode &amp; InstaBox Worker</h1>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(status, null, 2)}</pre>
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="OpenCode engineering prompt..." className="w-full rounded border border-zinc-800 bg-transparent p-2 text-sm" />
        <button onClick={run} className="rounded bg-blue-600 px-4 py-2 text-xs font-semibold text-white">Wake VM &amp; Run OpenCode</button>
        {out !== null && <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(out, null, 2)}</pre>}
      </div>
    </AppShell>
  );
}
