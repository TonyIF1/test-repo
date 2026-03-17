"use client";

import { formatNumber } from "@/lib/utils";
import { getStockStatus } from "@/lib/types";
import type { StockItem } from "@/lib/types";
import { cn } from "@/lib/utils";

interface StockTableProps {
  items: StockItem[];
  loading?: boolean;
}

function StockBadge({ qty }: { qty: number }) {
  const status = getStockStatus(qty);

  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium",
        status === "in_stock" && "bg-green-100 text-green-800",
        status === "low_stock" && "bg-orange-100 text-orange-800",
        status === "out_of_stock" && "bg-red-100 text-red-800"
      )}
    >
      {status === "in_stock" && "În stoc"}
      {status === "low_stock" && "Stoc redus"}
      {status === "out_of_stock" && "Epuizat"}
    </span>
  );
}

export function StockTable({ items, loading }: StockTableProps) {
  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="divide-y divide-gray-100">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="flex gap-4 p-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded flex-1" />
              <div className="h-4 bg-gray-200 rounded w-24" />
              <div className="h-4 bg-gray-200 rounded w-16" />
              <div className="h-4 bg-gray-200 rounded w-20" />
              <div className="h-4 bg-gray-200 rounded w-16" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 p-8 text-center">
        <svg
          className="w-12 h-12 text-gray-300 mx-auto mb-3"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"
          />
        </svg>
        <p className="text-gray-500 text-sm">Nu există produse înregistrate</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              <th className="text-left px-4 py-3 font-medium text-gray-500">Produs</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">SKU</th>
              <th className="text-right px-4 py-3 font-medium text-gray-500">Cantitate</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">UM</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map((item, idx) => (
              <tr key={idx} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 text-gray-900 font-medium">
                  {item.product_name}
                </td>
                <td className="px-4 py-3">
                  <code className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                    {item.sku || "-"}
                  </code>
                </td>
                <td className="px-4 py-3 text-right font-semibold tabular-nums">
                  <span
                    className={cn(
                      item.qty_on_hand <= 0
                        ? "text-red-600"
                        : item.qty_on_hand <= 10
                          ? "text-orange-600"
                          : "text-gray-900"
                    )}
                  >
                    {formatNumber(item.qty_on_hand)}
                  </span>
                </td>
                <td className="px-4 py-3 text-gray-500">{item.uom}</td>
                <td className="px-4 py-3">
                  <StockBadge qty={item.qty_on_hand} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
