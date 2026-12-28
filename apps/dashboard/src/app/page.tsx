"use client";

import { useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/api";

interface Employee {
  id: string;
  name: string;
  department: string;
  primary_model: string;
}

export default function FounderControlCenter() {
  const [health, setHealth] = useState<{ status: string; emergency_stop: boolean; employees_count: number } | null>(null);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [instruction, setInstruction] = useState("");
  const [reply, setReply] = useState("Ready for founder command.");
  const [revenue, setRevenue] = useState(0);

  async function refresh() {
    try {
      const [h, emps, rev] = await Promise.all([
        apiGet<{ status: string; emergency_stop: boolean; employees_count: number }>("/health"),
        apiGet<Employee[]>("/v1/employees"),
        apiGet<{ verified_revenue_inr: number }>("/v1/revenue"),
      ]);
      setHealth(h);
      setEmployees(emps);
      setRevenue(rev.verified_revenue_inr);
    } catch {
      setHealth(null);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function sendToCeo() {
    if (!instruction.trim()) return;
    const res = await apiPost<{ reply: string }>("/v1/ceo/converse", { instruction, session_id: "founder" });
    setReply(res.reply);
    refresh();
  }

  async function toggleStop() {
    await apiPost("/v1/emergency-stop", { active: !(health?.emergency_stop ?? false) });
    refresh();
  }

  return (
    <main className="mx-auto max-w-7xl p-6 space-y-6">
      <header className="flex flex-wrap items-center justify-between border-b border-slate-800 pb-4 gap-4">
        <div>
          <h1 className="text-2xl font-bold">Aixphonic AI Company OS</h1>
          <p className="text-sm text-slate-400">Founder & CEO: Srikanth • 22 AI Employees • 12 Model Endpoints • Asia/Kolkata</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="rounded-full bg-slate-800 px-3 py-1 text-xs">
            {health ? (health.emergency_stop ? "EMERGENCY STOPPED" : `ONLINE • ${health.employees_count} Employees`) : "API Offline"}
          </span>
          <button onClick={toggleStop} className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white">
            Emergency Stop
          </button>
        </div>
      </header>

      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 md:col-span-2 space-y-3">
          <h2 className="font-semibold">AI CEO Command Center (Tamil + English)</h2>
          <textarea
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
            rows={3}
            placeholder="Speak or type natural instruction for Aixphonic AI CEO..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-sm"
          />
          <button onClick={sendToCeo} className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold">
            Execute with AI CEO
          </button>
          <pre className="rounded-lg bg-slate-950 p-3 text-xs whitespace-pre-wrap">{reply}</pre>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
          <h2 className="font-semibold">Verified Revenue (Razorpay)</h2>
          <div className="text-3xl font-bold text-emerald-400">₹{revenue.toFixed(2)}</div>
          <p className="text-xs text-slate-400">Real verified webhooks only — zero fabricated metrics.</p>
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-4">
        <h2 className="font-semibold mb-3">22 AI Employees ({employees.length})</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-xs">
          {employees.map((e) => (
            <div key={e.id} className="rounded-lg border border-slate-800 bg-slate-950 p-2.5">
              <div className="font-semibold">{e.id} — {e.name}</div>
              <div className="text-slate-400">{e.department} • {e.primary_model}</div>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
