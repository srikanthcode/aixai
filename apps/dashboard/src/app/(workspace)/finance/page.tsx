"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet } from "@/lib/api";

export default function FinancePage() {
  const [ledger, setLedger] = useState<unknown>(null);
  useEffect(() => { apiGet("/v1/finance/ledger").then(setLedger).catch(() => {}); }, []);
  return (
    <AppShell>
      <div className="space-y-4 max-w-4xl">
        <h1 className="text-xl font-semibold">Finance &amp; Verified Ledger (Integer Paise)</h1>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(ledger, null, 2)}</pre>
      </div>
    </AppShell>
  );
}
