"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

interface Approval { id: string; title: string; status: string; risk_level: string; }

export default function ApprovalsPage() {
  const [items, setItems] = useState<Approval[]>([]);
  async function load() { setItems(await apiGet<Approval[]>("/v1/approvals").catch(() => [])); }
  useEffect(() => { load(); }, []);
  async function resolve(id: string, decision: string) {
    await apiPost(`/v1/approvals/${id}/resolve`, { decision });
    load();
  }
  return (
    <AppShell>
      <div className="space-y-4 max-w-4xl">
        <h1 className="text-xl font-semibold">Founder Approvals</h1>
        {items.map((a) => (
          <div key={a.id} className="rounded border border-zinc-800 p-3 flex items-center justify-between text-xs">
            <span>{a.title} ({a.risk_level}) — {a.status}</span>
            <div className="flex gap-2">
              <button onClick={() => resolve(a.id, "approved")} className="rounded bg-emerald-600 px-3 py-1 text-white">Approve</button>
              <button onClick={() => resolve(a.id, "rejected")} className="rounded bg-red-600 px-3 py-1 text-white">Reject</button>
            </div>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
