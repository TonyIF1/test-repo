import type {
  KPIData,
  OrdersResponse,
  OrdersParams,
  StockResponse,
  AuthResponse,
  LoginCredentials,
} from "./types";

class ApiError extends Error {
  constructor(
    message: string,
    public status: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function fetchWithAuth<T>(
  url: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(url, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (response.status === 401) {
    // Redirect to login on auth failure
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw new ApiError("Sesiunea a expirat. Vă rugăm să vă autentificați din nou.", 401);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.message || `Eroare server: ${response.status}`,
      response.status
    );
  }

  return response.json();
}

// Auth API
export async function login(credentials: LoginCredentials): Promise<AuthResponse> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(credentials),
    credentials: "include",
  });

  if (response.status === 401) {
    throw new ApiError("Credențiale incorecte", 401);
  }

  if (response.status === 429) {
    throw new ApiError("Prea multe încercări. Vă rugăm să așteptați 15 minute.", 429);
  }

  if (!response.ok) {
    throw new ApiError("Eroare la autentificare", response.status);
  }

  return response.json();
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", {
    method: "POST",
    credentials: "include",
  });
}

export async function refreshToken(): Promise<AuthResponse> {
  return fetchWithAuth<AuthResponse>("/api/auth/refresh", {
    method: "POST",
  });
}

// Dashboard API
export async function fetchKPIs(): Promise<KPIData> {
  return fetchWithAuth<KPIData>("/api/kpis");
}

export async function fetchOrders(params: OrdersParams = {}): Promise<OrdersResponse> {
  const searchParams = new URLSearchParams();
  if (params.page) searchParams.set("page", String(params.page));
  if (params.limit) searchParams.set("limit", String(params.limit));
  if (params.from_date) searchParams.set("from_date", params.from_date);
  if (params.to_date) searchParams.set("to_date", params.to_date);

  const query = searchParams.toString();
  return fetchWithAuth<OrdersResponse>(`/api/orders${query ? `?${query}` : ""}`);
}

export async function fetchStock(): Promise<StockResponse> {
  return fetchWithAuth<StockResponse>("/api/stock");
}

export { ApiError };
