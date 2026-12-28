"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Bot,
  CheckSquare,
  Cpu,
  CreditCard,
  LayoutDashboard,
  Moon,
  Plug,
  ShieldAlert,
  Sun,
  Terminal,
  Users,
} from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/executive", label: "AI CEO", icon: Bot },
  { href: "/employees", label: "22 Employees", icon: Users },
  { href: "/models", label: "Model Gateway", icon: Cpu },
  { href: "/computer-control", label: "Computer Control", icon: Terminal },
  { href: "/engineering", label: "OpenCode & VM", icon: Terminal },
  { href: "/finance", label: "Finance & Ledger", icon: CreditCard },
  { href: "/integrations", label: "Integrations", icon: Plug },
  { href: "/approvals", label: "Approvals", icon: CheckSquare },
  { href: "/security", label: "Security & Audit", icon: ShieldAlert },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [dark, setDark] = useState(true);
  const [collapsed, setCollapsed] = useState(false);
  const [emergencyStop, setEmergencyStop] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("aixphonic_theme");
    if (saved === "light") setDark(false);
    apiGet<{ emergency_stop: boolean }>("/health")
      .then((h) => setEmergencyStop(h.emergency_stop))
      .catch(() => {});

    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  function toggleTheme() {
    const next = !dark;
    setDark(next);
    localStorage.setItem("aixphonic_theme", next ? "dark" : "light");
  }

  async function toggleStop() {
    const res = await apiPost<{ emergency_stop: boolean }>("/v1/emergency-stop", { active: !emergencyStop });
    setEmergencyStop(res.emergency_stop);
  }

  return (
    <div className={dark ? "min-h-screen bg-zinc-950 text-zinc-100 flex" : "min-h-screen bg-zinc-50 text-zinc-900 flex"}>
      <aside className={`${collapsed ? "w-16" : "w-60"} border-r ${dark ? "border-zinc-800 bg-zinc-950" : "border-zinc-200 bg-white"} flex flex-col transition-all`}>
        <div className={`h-14 flex items-center justify-between px-4 border-b ${dark ? "border-zinc-800" : "border-zinc-200"}`}>
          {!collapsed && <span className="font-semibold tracking-tight text-sm">Aixphonic OS</span>}
          <button onClick={() => setCollapsed(!collapsed)} className="text-xs px-2 py-1 rounded border border-zinc-700/40">
            {collapsed ? "→" : "←"}
          </button>
        </div>
        <nav className="flex-1 p-2 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-md text-xs font-medium ${
                  active
                    ? dark
                      ? "bg-zinc-800 text-white"
                      : "bg-zinc-200 text-zinc-950"
                    : dark
                      ? "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-100"
                      : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className={`h-14 border-b ${dark ? "border-zinc-800 bg-zinc-950" : "border-zinc-200 bg-white"} px-6 flex items-center justify-between`}>
          <div className="flex items-center gap-3 text-xs text-zinc-400">
            <Activity className="h-3.5 w-3.5 text-emerald-500" />
            <span>Founder: Srikanth</span>
            <span>•</span>
            <span>Ctrl+K Command Palette</span>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={toggleTheme} className="p-2 rounded-md border border-zinc-700/40 text-xs" title="Toggle theme">
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              onClick={toggleStop}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                emergencyStop ? "bg-amber-600 text-white" : "bg-red-600 text-white"
              }`}
            >
              {emergencyStop ? "Resume Operations" : "Emergency Stop"}
            </button>
          </div>
        </header>

        <main className="flex-1 p-6 overflow-auto">{children}</main>
      </div>

      {cmdOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-start justify-center pt-24" onClick={() => setCmdOpen(false)}>
          <div className="w-full max-w-md rounded-lg border border-zinc-800 bg-zinc-900 p-4 space-y-2" onClick={(e) => e.stopPropagation()}>
            <div className="text-xs font-semibold text-zinc-400">Quick Navigation</div>
            {NAV_ITEMS.map((item) => (
              <Link key={item.href} href={item.href} onClick={() => setCmdOpen(false)} className="block px-3 py-2 rounded text-sm hover:bg-zinc-800">
                {item.label}
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
