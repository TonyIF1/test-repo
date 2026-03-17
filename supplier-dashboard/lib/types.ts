// Auth types
export interface LoginCredentials {
  username: string;
  password: string;
}

export interface AuthResponse {
  token: string;
  display_name: string;
  partner_id: number;
  expires_at: number;
}

export interface JWTPayload {
  partner_id: number;
  display_name: string;
  exp: number;
  iat?: number;
}

// KPI types
export interface KPIData {
  units_sold_current_month: number;
  units_sold_previous_month: number;
  orders_count_current_month: number;
  skus_in_stock: number;
  top_sku_name: string;
  top_sku_qty: number;
  daily_sales: DailySale[];
  last_updated: string;
}

export interface DailySale {
  date: string;
  qty: number;
}

// Order types
export interface Order {
  order_date: string;
  customer_name: string;
  product_name: string;
  qty_sold: number;
  uom: string;
}

export interface OrdersResponse {
  data: Order[];
  total: number;
  page: number;
  limit: number;
  last_updated: string;
}

export interface OrdersParams {
  page?: number;
  limit?: number;
  from_date?: string;
  to_date?: string;
}

// Stock types
export interface StockItem {
  product_name: string;
  sku: string;
  qty_on_hand: number;
  uom: string;
}

export interface StockResponse {
  data: StockItem[];
  last_updated: string;
}

export type StockStatus = "in_stock" | "low_stock" | "out_of_stock";

export function getStockStatus(qty: number): StockStatus {
  if (qty <= 0) return "out_of_stock";
  if (qty <= 10) return "low_stock";
  return "in_stock";
}

// API error
export interface ApiError {
  message: string;
  status: number;
}
