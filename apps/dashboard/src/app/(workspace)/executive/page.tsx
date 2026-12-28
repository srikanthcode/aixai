"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

export default function ExecutivePage() {
  const [instruction, setInstruction] = useState("");
  const [reply, setReply] = useState("");
  const [history, setHistory] = useState<Array<{ role: string; content: string; language?: string }>>([]);

  async function load() {
    setHistory(await apiGet("/v1/ceo/conversations/founder?limit=30").catch(() => []));
  }
  useEffect(() => { load(); }, []);

  async function send() {
    if (!instruction.trim()) return;
    const res = await apiPost<{ reply: string }>("/v1/ceo/converse", { instruction, session_id: "founder" });
    setReply(res.reply);
    setInstruction("");
    load();
  }

  return (
    <AppShell>
      <div className="space-y-4 max-w-4xl">
        <h1 className="text-xl font-semibold">AI CEO — Three-Brain Workspace</h1>
        <textarea value={instruction} onChange={(e) => setInstruction(e.target.value)} rows={3} className="w-full rounded border border-zinc-800 bg-transparent p-3 text-sm" placeholder="Tamil / English / mixed instruction..." />
        <button onClick={send} className="rounded bg-blue-600 px-4 py-2 text-xs font-semibold text-white">Send to AI CEO</button>
        {reply && <pre className="rounded border border-zinc-800 p-3 text-xs whitespace-pre-wrap">{reply}</pre>}
        <div className="space-y-2">
          {history.map((h, i) => (
            <div key={i} className="rounded border border-zinc-800 p-3 text-xs">
              <div className="font-semibold text-zinc-400">{h.role} ({h.language || "en"})</div>
              <div className="mt-1 whitespace-pre-wrap">{h.content}</div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
