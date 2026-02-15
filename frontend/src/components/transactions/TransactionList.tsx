import { useState } from "react";
import { useTransactions, useCategorizeTransaction } from "../../hooks/useTransactions";

export default function TransactionList() {
  const { data: transactions, isLoading } = useTransactions();
  const categorizeMutation = useCategorizeTransaction();
  const [categorizingId, setCategorizingId] = useState<number | null>(null);

  async function handleCategorize(id: number) {
    setCategorizingId(id);
    try {
      await categorizeMutation.mutateAsync(id);
    } finally {
      setCategorizingId(null);
    }
  }

  if (isLoading) return <div className="text-gray-400">Loading transactions...</div>;

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Transactions</h2>
      </div>

      <div className="bg-white rounded-xl shadow-sm border overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr className="text-left text-gray-500">
              <th className="px-6 py-3">Date</th>
              <th className="px-6 py-3">Description</th>
              <th className="px-6 py-3">Reference</th>
              <th className="px-6 py-3">Category</th>
              <th className="px-6 py-3 text-right">Debit</th>
              <th className="px-6 py-3 text-right">Credit</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3">AI</th>
            </tr>
          </thead>
          <tbody>
            {transactions?.map((txn) => {
              const totalDebit = txn.entries.reduce((s, e) => s + parseFloat(e.debit), 0);
              const totalCredit = txn.entries.reduce((s, e) => s + parseFloat(e.credit), 0);
              return (
                <tr key={txn.id} className="border-t hover:bg-gray-50">
                  <td className="px-6 py-4">{txn.date}</td>
                  <td className="px-6 py-4 font-medium">{txn.description}</td>
                  <td className="px-6 py-4 text-gray-500">{txn.reference || "-"}</td>
                  <td className="px-6 py-4">
                    {txn.category ? (
                      <span className="inline-flex items-center gap-1">
                        <span className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">
                          {txn.category}
                        </span>
                        {txn.ai_confidence && (
                          <span className="text-xs text-gray-400">
                            {Math.round(txn.ai_confidence * 100)}%
                          </span>
                        )}
                      </span>
                    ) : (
                      <span className="text-gray-300">Uncategorized</span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-right font-mono">${totalDebit.toFixed(2)}</td>
                  <td className="px-6 py-4 text-right font-mono">${totalCredit.toFixed(2)}</td>
                  <td className="px-6 py-4">
                    <span
                      className={`px-2 py-1 rounded text-xs font-medium ${
                        txn.status === "posted"
                          ? "bg-green-100 text-green-700"
                          : txn.status === "void"
                            ? "bg-red-100 text-red-700"
                            : "bg-yellow-100 text-yellow-700"
                      }`}
                    >
                      {txn.status}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    {!txn.category && (
                      <button
                        onClick={() => handleCategorize(txn.id)}
                        disabled={categorizingId === txn.id}
                        className="text-xs px-3 py-1 bg-primary-50 text-primary-700 rounded hover:bg-primary-100 disabled:opacity-50"
                      >
                        {categorizingId === txn.id ? "Analyzing..." : "Auto-Categorize"}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {(!transactions || transactions.length === 0) && (
          <div className="p-8 text-center text-gray-400">No transactions found.</div>
        )}
      </div>
    </div>
  );
}
