export const N8N_BASE_URL = process.env.N8N_BASE_URL || "https://kookooandco.app.n8n.cloud";

export const N8N_WEBHOOKS = {
  AUTH: `${N8N_BASE_URL}${process.env.N8N_WEBHOOK_PATH_AUTH || "/webhook/supplier-auth"}`,
  REFRESH: `${N8N_BASE_URL}${process.env.N8N_WEBHOOK_PATH_REFRESH || "/webhook/supplier-refresh"}`,
  KPIS: `${N8N_BASE_URL}${process.env.N8N_WEBHOOK_PATH_KPIS || "/webhook/supplier-kpis"}`,
  ORDERS: `${N8N_BASE_URL}${process.env.N8N_WEBHOOK_PATH_ORDERS || "/webhook/supplier-orders"}`,
  STOCK: `${N8N_BASE_URL}${process.env.N8N_WEBHOOK_PATH_STOCK || "/webhook/supplier-stock"}`,
} as const;

export const JWT_EXPIRY_HOURS = 8;
export const JWT_COOKIE_NAME = "kookoo_supplier_token";

export const RATE_LIMIT_MAX_ATTEMPTS = 5;
export const RATE_LIMIT_WINDOW_MS = 15 * 60 * 1000; // 15 minutes

export const APP_NAME = process.env.NEXT_PUBLIC_APP_NAME || "KooKoo Supplier Portal";
