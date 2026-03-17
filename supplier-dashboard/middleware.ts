import { NextRequest, NextResponse } from "next/server";
import { jwtVerify } from "jose";
import { JWT_COOKIE_NAME } from "./lib/constants";

const PROTECTED_PATHS = ["/dashboard"];
const PUBLIC_PATHS = ["/login", "/api/auth/login"];

function getJwtSecret(): Uint8Array {
  const secret = process.env.JWT_SECRET || "";
  return new TextEncoder().encode(secret);
}

// Simple in-memory rate limiting store (resets on cold start)
// For production with multiple instances, use Vercel KV
const rateLimitStore = new Map<string, { count: number; resetAt: number }>();

function checkRateLimit(ip: string): boolean {
  const now = Date.now();
  const windowMs = 15 * 60 * 1000; // 15 minutes
  const maxAttempts = 5;

  const record = rateLimitStore.get(ip);

  if (!record || now > record.resetAt) {
    rateLimitStore.set(ip, { count: 1, resetAt: now + windowMs });
    return true;
  }

  if (record.count >= maxAttempts) {
    return false;
  }

  record.count++;
  return true;
}

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Apply rate limiting to login endpoint
  if (pathname === "/api/auth/login" && request.method === "POST") {
    const ip =
      request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
      request.headers.get("x-real-ip") ||
      "unknown";

    if (!checkRateLimit(ip)) {
      return NextResponse.json(
        { message: "Prea multe încercări. Vă rugăm să așteptați 15 minute." },
        { status: 429 }
      );
    }
    return NextResponse.next();
  }

  // Check if path needs protection
  const isProtected = PROTECTED_PATHS.some((p) => pathname.startsWith(p));
  const isApiProtected =
    pathname.startsWith("/api/") &&
    !PUBLIC_PATHS.some((p) => pathname.startsWith(p));

  if (!isProtected && !isApiProtected) {
    return NextResponse.next();
  }

  // Get token from cookie
  const token = request.cookies.get(JWT_COOKIE_NAME)?.value;

  if (!token) {
    if (isApiProtected) {
      return NextResponse.json({ message: "Neautorizat" }, { status: 401 });
    }
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Verify JWT
  try {
    const secret = getJwtSecret();
    await jwtVerify(token, secret);
    return NextResponse.next();
  } catch {
    if (isApiProtected) {
      return NextResponse.json(
        { message: "Token invalid sau expirat" },
        { status: 401 }
      );
    }
    const response = NextResponse.redirect(new URL("/login", request.url));
    response.cookies.delete(JWT_COOKIE_NAME);
    return response;
  }
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/api/auth/login",
    "/api/kpis",
    "/api/orders",
    "/api/stock",
    "/api/auth/refresh",
  ],
};
