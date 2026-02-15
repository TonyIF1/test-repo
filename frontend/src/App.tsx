import { Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./store/auth";
import Layout from "./components/common/Layout";
import LoginPage from "./components/common/LoginPage";
import Dashboard from "./components/dashboard/Dashboard";
import TransactionList from "./components/transactions/TransactionList";
import InvoiceList from "./components/invoices/InvoiceList";
import ReportsPage from "./components/reports/ReportsPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="transactions" element={<TransactionList />} />
        <Route path="invoices" element={<InvoiceList />} />
        <Route path="reports" element={<ReportsPage />} />
      </Route>
    </Routes>
  );
}
