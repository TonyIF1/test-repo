"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchStock } from "@/lib/api";
import { StockTable } from "@/components/stock-table";
import { formatTime } from "@/lib/utils";
import { getStockStatus } from "@/lib/types";

export default function StockPage() {
  const { data, isLoading, isFetching, dataUpdatedAt, refetch } = useQuery({
    queryKey: ["stock"],
    queryFn: fetchStock,
    refetchInterval: 5 * 60 * 1000,
  });

  // Sort by qty ascending (low stock first)
  const sortedItems = data?.data
    ? [...data.data].sort((a, b) => a.qty_on_hand - b.qty_on_hand)
    : [];

  const inStockCount = sortedItems.filter(
    (i) => getStockStatus(i.qty_on_hand) === "in_stock"
  ).length;
  const lowStockCount = sortedItems.filter(
    (i) => getStockStatus(i.qty_on_hand) === "low_stock"
  ).length;
  const outOfStockCount = sortedItems.filter(
    (i) => getStockStatus(i.qty_on_hand) === "out_of_stock"
  ).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Stoc</h1>
          <p className="text-gray-500 text-sm mt-1">
            Situația curentă a stocurilor produselor dvs.
          </p>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          {isFetching && (
            <svg
              className="animate-spin h-4 w-4 text-[#2D6A2D]"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
          )}
          <button
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 transition-colors disabled:opacity-50"
          >
            Actualizare
          </button>
        </div>
      </div>

      {/* Summary badges */}
      {!isLoading && sortedItems.length > 0 && (
        <div className="flex flex-wrap gap-3">
          <div className="flex items-center gap-2 bg-green-50 text-green-700 px-3 py-1.5 rounded-full text-sm">
            <span className="w-2 h-2 rounded-full bg-green-500" />
            În stoc: <strong>{inStockCount}</strong>
          </div>
          <div className="flex items-center gap-2 bg-orange-50 text-orange-700 px-3 py-1.5 rounded-full text-sm">
            <span className="w-2 h-2 rounded-full bg-orange-500" />
            Stoc redus: <strong>{lowStockCount}</strong>
          </div>
          <div className="flex items-center gap-2 bg-red-50 text-red-700 px-3 py-1.5 rounded-full text-sm">
            <span className="w-2 h-2 rounded-full bg-red-500" />
            Epuizat: <strong>{outOfStockCount}</strong>
          </div>
        </div>
      )}

      {/* Updated at + auto-refresh notice */}
      {dataUpdatedAt > 0 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-500">
            {sortedItems.length} produse
          </p>
          <span className="text-xs text-gray-400">
            Actualizat la {formatTime(new Date(dataUpdatedAt).toISOString())} •
            auto-reîmprospătare la 5 min
          </span>
        </div>
      )}

      {/* Table */}
      <StockTable items={sortedItems} loading={isLoading} />
    </div>
  );
}
