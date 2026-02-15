import { useTransactions } from "../../hooks/useTransactions";
import { useInvoices } from "../../hooks/useInvoices";
import { useCashFlowForecast } from "../../hooks/useReports";
import ForecastChart from "../reports/ForecastChart";

export default function Dashboard() {
  const { data: transactions } = useTransactions();
  const { data: invoices } = useInvoices();
  const { data: forecast } = useCashFlowForecast(6);

  const pendingTxns = transactions?.filter((t) => t.status === "pending").length ?? 0;
  const overdueInvoices = invoices?.filter((i) => i.status === "overdue").length ?? 0;
  const totalReceivable = invoices
    ?.filter((i) => i.invoice_type === "receivable" && i.status !== "paid")
    .reduce((sum, i) => sum + parseFloat(i.total), 0) ?? 0;
  const totalPayable = invoices
    ?.filter((i) => i.invoice_type === "payable" && i.status !== "paid")
    .reduce((sum, i) => sum + parseFloat(i.total), 0) ?? 0;

  const stats = [
    { label: "Pending Transactions", value: pendingTxns, color: "bg-yellow-100 text-yellow-800" },
    { label: "Overdue Invoices", value: overdueInvoices, color: "bg-red-100 text-red-800" },
    { label: "Accounts Receivable", value: `$${totalReceivable.toLocaleString()}`, color: "bg-green-100 text-green-800" },
    { label: "Accounts Payable", value: `$${totalPayable.toLocaleString()}`, color: "bg-blue-100 text-blue-800" },
  ];

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h2>

      {/* Stats grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {stats.map((stat) => (
          <div key={stat.label} className="bg-white rounded-xl shadow-sm border p-6">
            <p className="text-sm text-gray-500">{stat.label}</p>
            <p className={`text-2xl font-bold mt-1 ${stat.color} inline-block px-2 py-1 rounded`}>
              {stat.value}
            </p>
          </div>
        ))}
      </div>

      {/* Forecast chart */}
      <div className="bg-white rounded-xl shadow-sm border p-6 mb-8">
        <h3 className="text-lg font-semibold mb-4">Cash Flow Forecast</h3>
        {forecast ? (
          <ForecastChart forecast={forecast} />
        ) : (
          <p className="text-gray-400 text-sm">Loading forecast data...</p>
        )}
      </div>

      {/* Recent transactions */}
      <div className="bg-white rounded-xl shadow-sm border p-6">
        <h3 className="text-lg font-semibold mb-4">Recent Transactions</h3>
        {transactions && transactions.length > 0 ? (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-gray-500 border-b">
                <th className="pb-2">Date</th>
                <th className="pb-2">Description</th>
                <th className="pb-2">Category</th>
                <th className="pb-2 text-right">Amount</th>
                <th className="pb-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {transactions.slice(0, 10).map((txn) => (
                <tr key={txn.id} className="border-b last:border-0">
                  <td className="py-3">{txn.date}</td>
                  <td className="py-3">{txn.description}</td>
                  <td className="py-3">
                    {txn.category && (
                      <span className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">
                        {txn.category}
                      </span>
                    )}
                  </td>
                  <td className="py-3 text-right font-mono">
                    ${txn.entries.reduce((s, e) => s + parseFloat(e.debit), 0).toFixed(2)}
                  </td>
                  <td className="py-3">
                    <span
                      className={clsx(
                        "px-2 py-1 rounded text-xs font-medium",
                        txn.status === "posted" && "bg-green-100 text-green-700",
                        txn.status === "pending" && "bg-yellow-100 text-yellow-700",
                        txn.status === "void" && "bg-red-100 text-red-700"
                      )}
                    >
                      {txn.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-gray-400 text-sm">No transactions yet.</p>
        )}
      </div>
    </div>
  );
}

function clsx(...classes: (string | boolean | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}
