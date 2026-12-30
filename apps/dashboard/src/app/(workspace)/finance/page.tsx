"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiGet, apiPost } from "@/lib/api";

type Variance = {
  target_inr: number;
  actual_inr: number;
  gap_inr: number;
  progress_percent: number;
  on_target: boolean;
  period?: string;
};

type Customers = {
  arpu_inr: number;
  required_paying_customers: number;
  implied_paying_customers_estimate: number;
  customer_gap_estimate: number;
  assumed_conversion_percent: number;
  qualified_visitors_needed_estimate: number | null;
  configured_qualified_visitors: number;
};

type Period = {
  period: string;
  revenue: Variance;
  expenses_inr: number;
  operating_budget_inr: number;
  net_inr: number;
  customers?: Customers;
  ledger_totals?: Record<string, string>;
};

type Action = { priority: number; action: string; basis: string };

type TargetsResponse = {
  targets: Record<string, number>;
  periods: Record<string, Period>;
  corrective_actions: Action[];
};

function inr(value: number) {
  return `₹${value.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

function Gap({ value }: { value: number }) {
  const tone = value >= 0 ? "text-emerald-400" : "text-rose-400";
  return <span className={tone}>{inr(value)}</span>;
}

export default function FinancePage() {
  const [data, setData] = useState<TargetsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await apiGet<TargetsResponse>("/v1/finance/targets"));
      setError(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to load verified revenue targets.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const act = async () => {
    setNotice("Queuing one corrective research task...");
    try {
      const res = await apiPost<{ created: boolean; task?: { id: string }; reason?: string }>(
        "/v1/finance/targets/act",
        {},
      );
      setNotice(
        res.created
          ? `Corrective task queued: ${res.task?.id}`
          : res.reason ?? "No action needed.",
      );
      await load();
    } catch (exc) {
      setNotice(exc instanceof Error ? exc.message : "Action failed.");
    }
  };

  if (loading) {
    return (
      <AppShell>
        <div className="space-y-4 max-w-5xl">
          <h1 className="text-xl font-semibold">Finance &amp; Revenue Targets</h1>
          <div className="h-40 animate-pulse rounded-lg border border-zinc-800" />
        </div>
      </AppShell>
    );
  }

  if (error || !data) {
    return (
      <AppShell>
        <div className="max-w-2xl space-y-3 rounded-lg border border-rose-900/60 bg-rose-950/20 p-5">
          <h1 className="text-xl font-semibold">Finance &amp; Revenue Targets</h1>
          <p className="text-sm text-rose-300">{error ?? "Target data is unavailable."}</p>
          <button
            onClick={() => void load()}
            className="rounded-md bg-rose-600 px-3 py-2 text-xs font-semibold text-white"
          >
            Retry
          </button>
        </div>
      </AppShell>
    );
  }

  const today = data.periods.today;
  const month = data.periods.this_month;

  return (
    <AppShell>
      <div className="space-y-6 max-w-6xl">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Finance &amp; Revenue Targets</h1>
            <p className="text-xs text-zinc-400">
              Actuals come from verified Razorpay payments and recorded expenses. Pipeline and quotes are not revenue.
            </p>
          </div>
          <button
            onClick={() => void load()}
            className="rounded-md border border-zinc-700 px-3 py-2 text-xs font-semibold text-zinc-200"
          >
            Refresh
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Metric
            label="Today vs target"
            value={inr(today.revenue.actual_inr)}
            hint={`Target ${inr(today.revenue.target_inr)} · ${today.revenue.progress_percent.toFixed(1)}%`}
          />
          <Metric
            label="This month vs target"
            value={inr(month.revenue.actual_inr)}
            hint={`Target ${inr(month.revenue.target_inr)} · ${month.revenue.progress_percent.toFixed(1)}%`}
          />
          <Metric
            label="Net this month"
            value={inr(month.net_inr)}
            hint={`Expenses ${inr(month.expenses_inr)} · budget ${inr(month.operating_budget_inr)}`}
          />
          <Metric
            label="Implied paying customers"
            value={month.customers ? String(month.customers.implied_paying_customers_estimate) : "—"}
            hint={
              month.customers
                ? `Required ${month.customers.required_paying_customers} · gap ${month.customers.customer_gap_estimate}`
                : "Customer math unavailable"
            }
          />
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <section className="rounded-lg border border-zinc-800 p-4">
            <h2 className="text-sm font-semibold">Period variance</h2>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="text-zinc-400">
                  <tr className="border-b border-zinc-800">
                    <th className="py-2 text-left">Period</th>
                    <th className="py-2 text-right">Actual</th>
                    <th className="py-2 text-right">Target</th>
                    <th className="py-2 text-right">Gap</th>
                    <th className="py-2 text-right">Progress</th>
                  </tr>
                </thead>
                <tbody>
                  {[today, month].map((row) => (
                    <tr key={row.period} className="border-b border-zinc-900">
                      <td className="py-2">{row.period}</td>
                      <td className="py-2 text-right">{inr(row.revenue.actual_inr)}</td>
                      <td className="py-2 text-right">{inr(row.revenue.target_inr)}</td>
                      <td className={`py-2 text-right ${row.revenue.gap_inr >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                        <Gap value={row.revenue.gap_inr} />
                      </td>
                      <td className="py-2 text-right">{row.revenue.progress_percent.toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-[11px] text-zinc-500">
              Periods are scoped in UTC by verified_at / created_at. Refunds are not yet modeled in this ledger.
            </p>
          </section>

          <section className="rounded-lg border border-zinc-800 p-4">
            <h2 className="text-sm font-semibold">Customer math</h2>
            {month.customers ? (
              <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
                <dt className="text-zinc-400">ARPU</dt>
                <dd className="text-right">{inr(month.customers.arpu_inr)}</dd>
                <dt className="text-zinc-400">Required paying customers</dt>
                <dd className="text-right">{month.customers.required_paying_customers}</dd>
                <dt className="text-zinc-400">Implied customers (estimate)</dt>
                <dd className="text-right">{month.customers.implied_paying_customers_estimate}</dd>
                <dt className="text-zinc-400">Customer gap (estimate)</dt>
                <dd className="text-right">{month.customers.customer_gap_estimate}</dd>
                <dt className="text-zinc-400">Assumed conversion</dt>
                <dd className="text-right">{month.customers.assumed_conversion_percent}%</dd>
                <dt className="text-zinc-400">Qualified visitors needed (estimate)</dt>
                <dd className="text-right">
                  {month.customers.qualified_visitors_needed_estimate ?? "—"}
                </dd>
              </dl>
            ) : (
              <p className="mt-3 text-xs text-zinc-400">Customer math unavailable.</p>
            )}
            <p className="mt-3 text-[11px] text-zinc-500">
              Implied customers divide verified monthly revenue by ARPU. They are estimates, not customer records.
            </p>
          </section>
        </div>

        <section className="rounded-lg border border-zinc-800 p-4">
          <h2 className="text-sm font-semibold">Configured targets</h2>
          <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-xs sm:grid-cols-4">
            <Target label="Daily target" value={inr(data.targets.daily_revenue_target_inr)} />
            <Target label="Monthly target" value={inr(data.targets.monthly_revenue_target_inr)} />
            <Target label="Monthly budget" value={inr(data.targets.monthly_operating_budget_inr)} />
            <Target label="ARPU" value={inr(data.targets.average_monthly_revenue_per_customer_inr)} />
            <Target label="Conversion assumption" value={`${data.targets.assumed_conversion_percent}%`} />
            <Target label="Required customers" value={String(data.targets.required_paying_customers)} />
            <Target label="Qualified visitors" value={String(data.targets.estimated_qualified_visitors)} />
            <Target
              label="Configured visitors"
              value={String(month.customers?.configured_qualified_visitors ?? data.targets.estimated_qualified_visitors)}
            />
          </dl>
        </section>

        <section className="rounded-lg border border-zinc-800 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold">Corrective actions</h2>
            <button
              onClick={() => void act()}
              className="rounded-md border border-zinc-700 px-3 py-2 text-xs font-semibold text-zinc-200"
            >
              Create corrective task
            </button>
          </div>
          {notice && <p className="mt-2 text-xs text-zinc-400">{notice}</p>}
          <ul className="mt-3 space-y-2 text-xs">
            {data.corrective_actions.map((item) => (
              <li key={item.priority} className="rounded-md border border-zinc-800 p-3">
                <div className="font-medium text-zinc-200">{item.action}</div>
                <div className="mt-1 text-zinc-400">{item.basis}</div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </AppShell>
  );
}

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-lg border border-zinc-800 p-4">
      <div className="text-xs text-zinc-400">{label}</div>
      <div className="mt-1 text-2xl font-semibold">{value}</div>
      <div className="mt-1 text-[11px] text-zinc-500">{hint}</div>
    </div>
  );
}

function Target({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-zinc-400">{label}</dt>
      <dd className="text-right font-medium">{value}</dd>
    </div>
  );
}