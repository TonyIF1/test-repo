import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { CashFlowForecast } from "../../types";

interface Props {
  forecast: CashFlowForecast;
}

export default function ForecastChart({ forecast }: Props) {
  const data = forecast.data_points.map((p) => ({
    date: p.date,
    predicted: parseFloat(p.predicted_value),
    lower: parseFloat(p.lower_bound),
    upper: parseFloat(p.upper_bound),
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="date" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip
          formatter={(value: number) => [`$${value.toLocaleString()}`, ""]}
        />
        <Area
          type="monotone"
          dataKey="upper"
          stroke="none"
          fill="#93c5fd"
          fillOpacity={0.3}
        />
        <Area
          type="monotone"
          dataKey="lower"
          stroke="none"
          fill="#ffffff"
          fillOpacity={1}
        />
        <Area
          type="monotone"
          dataKey="predicted"
          stroke="#2563eb"
          fill="#3b82f6"
          fillOpacity={0.1}
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
