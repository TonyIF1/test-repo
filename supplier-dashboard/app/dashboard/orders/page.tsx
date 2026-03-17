"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchOrders } from "@/lib/api";
import { OrdersTable } from "@/components/orders-table";
import {
  exportToCSV,
  formatTime,
  toApiDate,
  getFirstDayOfMonth,
  getLastDayOfMonth,
  formatDate,
} from "@/lib/utils";

const PAGE_SIZE = 50;

export default function OrdersPage() {
  const [page, setPage] = useState(1);
  const [fromDate, setFromDate] = useState(toApiDate(getFirstDayOfMonth()));
  const [toDate, setToDate] = useState(toApiDate(getLastDayOfMonth()));

  const { data, isLoading, isFetching, dataUpdatedAt, refetch } = useQuery({
    queryKey: ["orders", { page, limit: PAGE_SIZE, from_date: fromDate, to_date: toDate }],
    queryFn: () =>
      fetchOrders({ page, limit: PAGE_SIZE, from_date: fromDate, to_date: toDate }),
    refetchInterval: 5 * 60 * 1000,
  });

  const totalPages = data ? Math.ceil(data.total / PAGE_SIZE) : 0;

  function handleExport() {
    if (!data?.data) return;
    const rows = data.data.map((o) => ({
      Data: formatDate(o.order_date),
      Client: o.customer_name,
      Produs: o.product_name,
      Cantitate: o.qty_sold,
      UM: o.uom,
    }));
    exportToCSV(rows, `comenzi-${fromDate}-${toDate}.csv`);
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Comenzi</h1>
        <p className="text-gray-500 text-sm mt-1">
          Istoricul comenzilor ce conțin produsele dvs.
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-end">
          <div className="flex-1 min-w-0">
            <label className="block text-xs font-medium text-gray-500 mb-1">
              De la data
            </label>
            <input
              type="date"
              value={fromDate}
              onChange={(e) => {
                setFromDate(e.target.value);
                setPage(1);
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#2D6A2D]"
            />
          </div>
          <div className="flex-1 min-w-0">
            <label className="block text-xs font-medium text-gray-500 mb-1">
              Până la data
            </label>
            <input
              type="date"
              value={toDate}
              onChange={(e) => {
                setToDate(e.target.value);
                setPage(1);
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#2D6A2D]"
            />
          </div>
          <div className="flex gap-2 flex-shrink-0">
            <button
              onClick={() => refetch()}
              disabled={isFetching}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 transition-colors disabled:opacity-50"
            >
              {isFetching ? "Se actualizează..." : "Actualizare"}
            </button>
            <button
              onClick={handleExport}
              disabled={!data?.data?.length}
              className="px-3 py-2 bg-[#2D6A2D] hover:bg-[#3D8A3D] disabled:bg-gray-200 text-white text-sm rounded-lg transition-colors flex items-center gap-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Export CSV
            </button>
          </div>
        </div>
      </div>

      {/* Updated at */}
      {dataUpdatedAt > 0 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-500">
            {data?.total ?? 0} comenzi găsite
          </p>
          <span className="text-xs text-gray-400">
            Actualizat la {formatTime(new Date(dataUpdatedAt).toISOString())}
          </span>
        </div>
      )}

      {/* Table */}
      <OrdersTable orders={data?.data || []} loading={isLoading} />

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-40 hover:bg-gray-50 transition-colors"
          >
            ← Anterior
          </button>
          <span className="text-sm text-gray-600">
            Pagina {page} din {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-40 hover:bg-gray-50 transition-colors"
          >
            Următor →
          </button>
        </div>
      )}
    </div>
  );
}
