"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet } from "@/lib/api";

export default function IntegrationsPage() {
  const [items, setItems] = useState<unknown[]>([]);
  useEffect(() => { apiGet<unknown[]>("/v1/integrations").then(setItems).catch(() => {}); }, []);
  return (
    <AppShell>
      <div className="space-y-4 max-w-5xl">
        <h1 className="text-xl font-semibold">Integrations Center</h1>
        <pre className="rounded border border-zinc-800 p-3 text-xs overflow-auto">{JSON.stringify(items, null, 2)}</pre>
      </div>
    </AppShell>
  );
}
