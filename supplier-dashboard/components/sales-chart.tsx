"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { DailySale } from "@/lib/types";
import { formatDate, formatNumber } from "@/lib/utils";

interface SalesChartProps {
  data: DailySale[];
  loading?: boolean;
}

function CustomTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: { value: number }[];
  label?: string;
}) {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg shadow-lg px-3 py-2 text-sm">
        <p className="text-gray-500 mb-1">{label ? formatDate(label) : ""}</p>
        <p className="font-semibold text-gray-900">
          {formatNumber(payload[0].value)} buc
        </p>
      </div>
    );
  }
  return null;
}

export function SalesChart({ data, loading }: SalesChartProps) {
  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <div className="h-4 bg-gray-200 rounded w-48 mb-4 animate-pulse" />
        <div className="h-48 bg-gray-100 rounded-lg animate-pulse" />
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h3 className="text-sm font-medium text-gray-700 mb-4">
          Vânzări zilnice — ultimele 30 zile
        </h3>
        <div className="h-48 flex items-center justify-center text-gray-400 text-sm">
          Nu există date de vânzări
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <h3 className="text-sm font-medium text-gray-700 mb-4">
        Vânzări zilnice — ultimele 30 zile
      </h3>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart
          data={data}
          margin={{ top: 5, right: 10, left: 0, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis
            dataKey="date"
            tickFormatter={(d) => {
              const date = new Date(d);
              return `${date.getDate()}.${date.getMonth() + 1}`;
            }}
            tick={{ fontSize: 11, fill: "#9ca3af" }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            tickFormatter={(v) => formatNumber(v)}
            tick={{ fontSize: 11, fill: "#9ca3af" }}
            axisLine={false}
            tickLine={false}
            width={50}
          />
          <Tooltip content={<CustomTooltip />} />
          <Line
            type="monotone"
            dataKey="qty"
            stroke="#2D6A2D"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: "#2D6A2D" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
