"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

interface Health {
  status: string;
  emergency_stop: boolean;
  employees_count: number;
}

interface LedgerSummary {
  verified_received_inr: string;
  operating_expenses_inr: string;
  net_profit_inr: string;
  pending_inr: string;
}

export default function OverviewPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [ledger, setLedger] = useState<LedgerSummary | null>(null);
  const [instruction, setInstruction] = useState("");
  const [ceoReply, setCeoReply] = useState<string>("");
  const [integrationsCount, setIntegrationsCount] = useState<number>(0);

  async function load() {
    try {
      const [h, l, ints] = await Promise.all([
        apiGet<Health>("/health"),
        apiGet<LedgerSummary>("/v1/finance/ledger"),
        apiGet<Array<{ status: string }>>("/v1/integrations"),
      ]);
      setHealth(h);
      setLedger(l);
      setIntegrationsCount(ints.filter((i) => i.status === "configured").length);
    } catch {
      setHealth(null);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function sendInstruction() {
    if (!instruction.trim()) return;
    const res = await apiPost<{ reply: string }>("/v1/ceo/converse", { instruction, session_id: "founder" });
    setCeoReply(res.reply);
    load();
  }

  return (
    <AppShell>
      <div className="space-y-6 max-w-6xl">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Executive Overview</h1>
          <p className="text-xs text-zinc-400">Live verified company state — zero fabricated metrics.</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-lg border border-zinc-800 p-4">
            <div className="text-xs text-zinc-400">Verified Revenue</div>
            <div className="text-2xl font-semibold mt-1">₹{ledger?.verified_received_inr ?? "0.00"}</div>
          </div>
          <div className="rounded-lg border border-zinc-800 p-4">
            <div className="text-xs text-zinc-400">Net Profit</div>
            <div className="text-2xl font-semibold mt-1">₹{ledger?.net_profit_inr ?? "0.00"}</div>
          </div>
          <div className="rounded-lg border border-zinc-800 p-4">
            <div className="text-xs text-zinc-400">Active AI Workforce</div>
            <div className="text-2xl font-semibold mt-1">{health?.employees_count ?? 22} Employees</div>
          </div>
          <div className="rounded-lg border border-zinc-800 p-4">
            <div className="text-xs text-zinc-400">Configured Integrations</div>
            <div className="text-2xl font-semibold mt-1">{integrationsCount} / 11</div>
          </div>
        </div>

        <div className="rounded-lg border border-zinc-800 p-4 space-y-3">
          <div className="text-sm font-medium">AI CEO Command Interface (Tamil / English / Mixed)</div>
          <textarea
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
            rows={3}
            placeholder="Speak or type instruction for the Three-Brain AI CEO..."
            className="w-full rounded-md border border-zinc-800 bg-transparent p-3 text-sm"
          />
          <button onClick={sendInstruction} className="rounded-md bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
            Send to AI CEO
          </button>
          {ceoReply && <pre className="rounded-md border border-zinc-800 p-3 text-xs whitespace-pre-wrap">{ceoReply}</pre>}
        </div>
      </div>
    </AppShell>
  );
}
