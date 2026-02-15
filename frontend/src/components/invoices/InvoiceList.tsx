import { useInvoices } from "../../hooks/useInvoices";

export default function InvoiceList() {
  const { data: invoices, isLoading } = useInvoices();

  if (isLoading) return <div className="text-gray-400">Loading invoices...</div>;

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Invoices</h2>
      </div>

      <div className="grid gap-4">
        {invoices?.map((inv) => (
          <div key={inv.id} className="bg-white rounded-xl shadow-sm border p-6">
            <div className="flex justify-between items-start">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="font-semibold text-lg">{inv.invoice_number}</h3>
                  <span
                    className={`px-2 py-1 rounded text-xs font-medium ${
                      inv.status === "paid"
                        ? "bg-green-100 text-green-700"
                        : inv.status === "overdue"
                          ? "bg-red-100 text-red-700"
                          : inv.status === "sent"
                            ? "bg-blue-100 text-blue-700"
                            : "bg-gray-100 text-gray-700"
                    }`}
                  >
                    {inv.status}
                  </span>
                  <span
                    className={`px-2 py-1 rounded text-xs ${
                      inv.invoice_type === "receivable"
                        ? "bg-green-50 text-green-600"
                        : "bg-orange-50 text-orange-600"
                    }`}
                  >
                    {inv.invoice_type === "receivable" ? "Receivable" : "Payable"}
                  </span>
                </div>
                <p className="text-gray-500 mt-1">{inv.counterparty_name}</p>
                <p className="text-sm text-gray-400 mt-1">
                  Due: {inv.due_date}
                </p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold">${parseFloat(inv.total).toLocaleString()}</p>
                <p className="text-sm text-gray-400">
                  {inv.line_items.length} line item{inv.line_items.length !== 1 ? "s" : ""}
                </p>
              </div>
            </div>
          </div>
        ))}
        {(!invoices || invoices.length === 0) && (
          <div className="bg-white rounded-xl shadow-sm border p-8 text-center text-gray-400">
            No invoices yet.
          </div>
        )}
      </div>
    </div>
  );
}
