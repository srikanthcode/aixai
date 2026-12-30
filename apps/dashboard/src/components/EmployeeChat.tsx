"use client";

import { useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";

interface EmployeeProfile {
  employee_id: string;
  name: string;
  department: string;
  role: string;
  personality: string;
  greeting: string;
  model: string;
  tools: string[];
}

interface ChatMessage {
  role: "founder" | "employee";
  content: string;
  meta?: string;
}

interface ChatResponse {
  reply: string;
  action_taken?: boolean;
  task_id?: string | null;
}

const QUICK_PROMPTS = ["Hello", "What is your role?", "Give me status"];

export function EmployeeChat({ employeeId }: { employeeId: string }) {
  const [profile, setProfile] = useState<EmployeeProfile | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let active = true;
    setProfile(null);
    setMessages([]);
    setError("");
    apiGet<EmployeeProfile>(`/v1/employees/${employeeId}/profile`)
      .then((p) => {
        if (!active) return;
        setProfile(p);
        setMessages([{ role: "employee", content: p.greeting }]);
      })
      .catch((e) => active && setError(String(e?.message || e)));
    return () => {
      active = false;
    };
  }, [employeeId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  async function sendMessage(text: string) {
    const message = text.trim();
    if (!message || sending) return;
    setInput("");
    setError("");
    setMessages((prev) => [...prev, { role: "founder", content: message }]);
    setSending(true);
    try {
      const res = await apiPost<ChatResponse>(`/v1/employees/${employeeId}/chat`, { message });
      const metaParts: string[] = [];
      if (res.action_taken) metaParts.push("Task created");
      if (res.task_id) metaParts.push(`task ${res.task_id.slice(0, 8)}`);
      setMessages((prev) => [
        ...prev,
        { role: "employee", content: res.reply, meta: metaParts.join(" · ") || undefined },
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="rounded-lg border border-zinc-800 flex flex-col h-[520px]">
      <div className="border-b border-zinc-800 p-4">
        {profile ? (
          <>
            <div className="text-sm font-semibold">{profile.name}</div>
            <div className="text-xs text-zinc-400">{profile.role} · {profile.department}</div>
            <div className="text-[11px] text-zinc-500 mt-1">{profile.personality}</div>
            <div className="text-[11px] text-zinc-500">Model: {profile.model}</div>
          </>
        ) : (
          <div className="text-xs text-zinc-500">Loading profile…</div>
        )}
      </div>
      <div className="flex-1 overflow-auto p-4 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={m.role === "founder" ? "flex justify-end" : "flex justify-start"}>
            <div className={`max-w-[85%] rounded-lg px-3 py-2 text-xs whitespace-pre-wrap ${m.role === "founder" ? "bg-blue-600 text-white" : "bg-zinc-900 border border-zinc-800 text-zinc-200"}`}>
              {m.content}
              {m.meta && <div className="mt-1 text-[10px] text-zinc-400">{m.meta}</div>}
            </div>
          </div>
        ))}
        {sending && <div className="text-xs text-zinc-500">Employee is responding…</div>}
        <div ref={endRef} />
      </div>
      <div className="border-t border-zinc-800 p-3 space-y-2">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              onClick={() => sendMessage(q)}
              disabled={sending}
              className="rounded-full border border-zinc-700 px-2.5 py-1 text-[11px] text-zinc-300 hover:bg-zinc-800 disabled:opacity-40"
            >
              {q}
            </button>
          ))}
        </div>
        {error && <div className="text-[11px] text-red-400">{error}</div>}
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage(input);
              }
            }}
            placeholder="Talk to this employee or assign work…"
            className="flex-1 rounded border border-zinc-800 bg-transparent px-3 py-2 text-xs outline-none focus:border-zinc-600"
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={sending || !input.trim()}
            className="rounded bg-blue-600 px-3 py-2 text-xs font-semibold text-white disabled:opacity-40 flex items-center gap-1.5"
          >
            <Send className="h-3.5 w-3.5" /> Send
          </button>
        </div>
      </div>
    </div>
  );
}
