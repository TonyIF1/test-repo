import { cn, formatNumber } from "@/lib/utils";

interface KpiCardProps {
  title: string;
  value: string | number;
  delta?: number;
  subtitle?: string;
  icon?: React.ReactNode;
  loading?: boolean;
}

export function KpiCard({ title, value, delta, subtitle, icon, loading }: KpiCardProps) {
  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 p-5 animate-pulse">
        <div className="h-4 bg-gray-200 rounded w-3/4 mb-3" />
        <div className="h-8 bg-gray-200 rounded w-1/2 mb-2" />
        <div className="h-3 bg-gray-200 rounded w-1/3" />
      </div>
    );
  }

  const isPositive = delta !== undefined && delta >= 0;
  const isNeutral = delta === undefined || delta === 0;

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <p className="text-sm font-medium text-gray-500 leading-tight">{title}</p>
        {icon && (
          <div className="w-9 h-9 rounded-lg bg-[#2D6A2D]/10 flex items-center justify-center text-[#2D6A2D] flex-shrink-0">
            {icon}
          </div>
        )}
      </div>

      <div className="mt-1">
        <p className="text-2xl font-bold text-gray-900">
          {typeof value === "number" ? formatNumber(value) : value}
        </p>

        {(delta !== undefined || subtitle) && (
          <div className="mt-2 flex items-center gap-2">
            {delta !== undefined && delta !== 0 && (
              <span
                className={cn(
                  "inline-flex items-center text-xs font-medium px-1.5 py-0.5 rounded-full",
                  isPositive
                    ? "text-green-700 bg-green-100"
                    : "text-red-700 bg-red-100"
                )}
              >
                {isPositive ? "▲" : "▼"} {Math.abs(delta)}%
              </span>
            )}
            {subtitle && (
              <span className="text-xs text-gray-400">{subtitle}</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
