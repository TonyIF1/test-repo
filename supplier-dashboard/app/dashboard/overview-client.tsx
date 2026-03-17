"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchKPIs, fetchOrders } from "@/lib/api";
import { KpiCard } from "@/components/kpi-card";
import { SalesChart } from "@/components/sales-chart";
import { OrdersTable } from "@/components/orders-table";
import { calcDelta, formatTime, toApiDate, getFirstDayOfMonth } from "@/lib/utils";

interface DashboardOverviewProps {
  displayName: string;
}

export function DashboardOverview({ displayName }: DashboardOverviewProps) {
  const {
    data: kpis,
    isLoading: kpisLoading,
    dataUpdatedAt: kpisUpdatedAt,
  } = useQuery({
    queryKey: ["kpis"],
    queryFn: fetchKPIs,
    refetchInterval: 10 * 60 * 1000, // 10 minutes
  });

  const fromDate = toApiDate(getFirstDayOfMonth());
  const {
    data: ordersData,
    isLoading: ordersLoading,
    dataUpdatedAt: ordersUpdatedAt,
  } = useQuery({
    queryKey: ["orders", { page: 1, limit: 10, from_date: fromDate }],
    queryFn: () => fetchOrders({ page: 1, limit: 10, from_date: fromDate }),
    refetchInterval: 5 * 60 * 1000, // 5 minutes
  });

  const delta = kpis
    ? calcDelta(
        kpis.units_sold_current_month,
        kpis.units_sold_previous_month
      )
    : undefined;

  const hour = new Date().getHours();
  const greeting =
    hour < 12 ? "Bună dimineața" : hour < 18 ? "Bună ziua" : "Bună seara";

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          {greeting}, {displayName}!
        </h1>
        <p className="text-gray-500 text-sm mt-1">
          Prezentare generală a performanței produselor dvs.
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          title="Unități vândute luna aceasta"
          value={kpis?.units_sold_current_month ?? 0}
          delta={delta}
          subtitle="față de luna trecută"
          loading={kpisLoading}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
            </svg>
          }
        />
        <KpiCard
          title="Comenzi active"
          value={kpis?.orders_count_current_month ?? 0}
          subtitle="luna aceasta"
          loading={kpisLoading}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          }
        />
        <KpiCard
          title="SKU-uri în stoc"
          value={kpis?.skus_in_stock ?? 0}
          subtitle="produse disponibile"
          loading={kpisLoading}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
            </svg>
          }
        />
        <KpiCard
          title="Cel mai vândut produs"
          value={kpis?.top_sku_name || "-"}
          subtitle={kpis ? `${kpis.top_sku_qty} buc luna aceasta` : undefined}
          loading={kpisLoading}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
            </svg>
          }
        />
      </div>

      {/* Chart */}
      {kpisUpdatedAt > 0 && (
        <div className="flex items-center justify-end">
          <span className="text-xs text-gray-400">
            Actualizat la {formatTime(new Date(kpisUpdatedAt).toISOString())}
          </span>
        </div>
      )}
      <SalesChart data={kpis?.daily_sales || []} loading={kpisLoading} />

      {/* Recent Orders */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-gray-900">
            Ultimele comenzi
          </h2>
          {ordersUpdatedAt > 0 && (
            <span className="text-xs text-gray-400">
              Actualizat la{" "}
              {formatTime(new Date(ordersUpdatedAt).toISOString())}
            </span>
          )}
        </div>
        <OrdersTable
          orders={ordersData?.data || []}
          loading={ordersLoading}
        />
      </div>
    </div>
  );
}
