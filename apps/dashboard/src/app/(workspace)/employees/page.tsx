"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet } from "@/lib/api";

interface Employee { id: string; name: string; department: string; primary_model: string; status: string; }

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  useEffect(() => { apiGet<Employee[]>("/v1/employees").then(setEmployees).catch(() => {}); }, []);
  return (
    <AppShell>
      <div className="space-y-4 max-w-6xl">
        <h1 className="text-xl font-semibold">22 AI Employees</h1>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {employees.map((e) => (
            <div key={e.id} className="rounded-lg border border-zinc-800 p-3 text-xs space-y-1">
              <div className="font-semibold">{e.id} — {e.name}</div>
              <div className="text-zinc-400">{e.department} • {e.status}</div>
              <div className="text-zinc-500">{e.primary_model}</div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
