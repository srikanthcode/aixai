"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { EmployeeChat } from "@/components/EmployeeChat";
import { apiGet } from "@/lib/api";

interface Employee {
  id: string;
  name: string;
  department: string;
  primary_model: string;
  status: string;
}

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [selectedId, setSelectedId] = useState<string>("emp-01");

  useEffect(() => {
    apiGet<Employee[]>("/v1/employees").then(setEmployees).catch(() => {});
  }, []);

  return (
    <AppShell>
      <div className="space-y-4 max-w-7xl">
        <div>
          <h1 className="text-xl font-semibold">22 AI Employees</h1>
          <p className="text-xs text-zinc-400">Select an employee to talk or assign work. Replies come from live records.</p>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-[380px_1fr] gap-4">
          <div className="space-y-2 max-h-[620px] overflow-auto pr-1">
            {employees.map((e) => (
              <button
                key={e.id}
                onClick={() => setSelectedId(e.id)}
                className={`w-full text-left rounded-lg border p-3 text-xs space-y-1 transition-colors ${
                  selectedId === e.id ? "border-zinc-500 bg-zinc-900" : "border-zinc-800 hover:border-zinc-700"
                }`}
              >
                <div className="font-semibold">{e.id} — {e.name}</div>
                <div className="text-zinc-400">{e.department} · {e.status}</div>
                <div className="text-zinc-500">{e.primary_model}</div>
              </button>
            ))}
          </div>
          <EmployeeChat employeeId={selectedId} />
        </div>
      </div>
    </AppShell>
  );
}
