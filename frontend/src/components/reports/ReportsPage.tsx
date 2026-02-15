import { useState } from "react";
import { useCashFlowForecast } from "../../hooks/useReports";
import ForecastChart from "./ForecastChart";

export default function ReportsPage() {
  const [months, setMonths] = useState(6);
  const { data: forecast, isLoading } = useCashFlowForecast(months);

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Reports</h2>

      {/* Cash Flow Forecast */}
      <div className="bg-white rounded-xl shadow-sm border p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold">Cash Flow Forecast</h3>
          <select
            value={months}
            onChange={(e) => setMonths(Number(e.target.value))}
            className="border rounded-lg px-3 py-1.5 text-sm"
          >
            <option value={3}>3 months</option>
            <option value={6}>6 months</option>
            <option value={12}>12 months</option>
            <option value={24}>24 months</option>
          </select>
        </div>
        {isLoading ? (
          <div className="h-[300px] flex items-center justify-center text-gray-400">
            Generating forecast...
          </div>
        ) : forecast ? (
          <ForecastChart forecast={forecast} />
        ) : (
          <div className="h-[300px] flex items-center justify-center text-gray-400">
            No data available for forecasting.
          </div>
        )}
      </div>

      {/* Report actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl shadow-sm border p-6">
          <h4 className="font-semibold mb-2">Balance Sheet</h4>
          <p className="text-sm text-gray-500 mb-4">
            View assets, liabilities, and equity at a point in time.
          </p>
          <button className="text-sm px-4 py-2 bg-primary-50 text-primary-700 rounded-lg hover:bg-primary-100">
            Generate Report
          </button>
        </div>
        <div className="bg-white rounded-xl shadow-sm border p-6">
          <h4 className="font-semibold mb-2">Income Statement</h4>
          <p className="text-sm text-gray-500 mb-4">
            Revenue and expenses over a specified period.
          </p>
          <button className="text-sm px-4 py-2 bg-primary-50 text-primary-700 rounded-lg hover:bg-primary-100">
            Generate Report
          </button>
        </div>
        <div className="bg-white rounded-xl shadow-sm border p-6">
          <h4 className="font-semibold mb-2">AI Receipt Scanner</h4>
          <p className="text-sm text-gray-500 mb-4">
            Upload receipts and invoices for AI-powered data extraction.
          </p>
          <button className="text-sm px-4 py-2 bg-primary-50 text-primary-700 rounded-lg hover:bg-primary-100">
            Upload Receipt
          </button>
        </div>
      </div>
    </div>
  );
}
