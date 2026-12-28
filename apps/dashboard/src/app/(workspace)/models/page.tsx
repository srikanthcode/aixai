"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

export default function ModelsPage() {
  const [models, setModels] = useState<unknown>(null);
  const [health, setHealth] = useState<unknown>(null);
  useEffect(() => {
    apiGet("/v1/models").then(setModels).catch(() => {});
    apiGet("/v1/models/health").then(setHealth).catch(() => {});
  }, []);
  async function verify() {
    setHealth(await apiPost("/v1/models/verify", {}));
  }
  return (
    <AppShell>
      <div className="space-y-4 max-w-5xl">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold">12-Endpoint Model Gateway</h1>
          <button onClick={verify} className="rounded bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white">Verify Capabilities</button>
        </div>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(health, null, 2)}</pre>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(models, null, 2)}</pre>
      </div>
    </AppShell>
  );
}
