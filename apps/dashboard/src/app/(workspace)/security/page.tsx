"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet } from "@/lib/api";

export default function SecurityPage() {
  const [audit, setAudit] = useState<unknown[]>([]);
  useEffect(() => { apiGet<unknown[]>("/v1/audit?limit=50").then(setAudit).catch(() => {}); }, []);
  return (
    <AppShell>
      <div className="space-y-4 max-w-5xl">
        <h1 className="text-xl font-semibold">Security &amp; Audit Logs</h1>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(audit, null, 2)}</pre>
      </div>
    </AppShell>
  );
}
