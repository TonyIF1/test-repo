export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  organization_id: number | null;
}

export interface Account {
  id: number;
  code: string;
  name: string;
  account_type: string;
  parent_id: number | null;
  balance: string;
  is_active: boolean;
}

export interface JournalEntry {
  id: number;
  account_id: number;
  debit: string;
  credit: string;
}

export interface Transaction {
  id: number;
  date: string;
  description: string;
  reference: string | null;
  status: string;
  category: string | null;
  ai_confidence: number | null;
  notes: string | null;
  entries: JournalEntry[];
}

export interface InvoiceLineItem {
  id: number;
  description: string;
  quantity: string;
  unit_price: string;
  amount: string;
}

export interface Invoice {
  id: number;
  invoice_number: string;
  invoice_type: string;
  counterparty_name: string;
  counterparty_email: string | null;
  issue_date: string;
  due_date: string;
  subtotal: string;
  tax_amount: string;
  total: string;
  status: string;
  notes: string | null;
  line_items: InvoiceLineItem[];
}

export interface ForecastPoint {
  date: string;
  predicted_value: string;
  lower_bound: string;
  upper_bound: string;
}

export interface CashFlowForecast {
  metric: string;
  historical_start: string;
  forecast_start: string;
  forecast_end: string;
  data_points: ForecastPoint[];
}
