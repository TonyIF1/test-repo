import { NextRequest, NextResponse } from "next/server";
import { verifyJWT, getTokenFromCookie } from "@/lib/auth";
import { N8N_WEBHOOKS, JWT_COOKIE_NAME } from "@/lib/constants";

export async function GET(request: NextRequest) {
  try {
    const cookieHeader = request.headers.get("cookie");
    const token =
      getTokenFromCookie(cookieHeader) ||
      request.cookies.get(JWT_COOKIE_NAME)?.value;

    if (!token) {
      return NextResponse.json({ message: "Neautorizat" }, { status: 401 });
    }

    const payload = await verifyJWT(token);
    if (!payload) {
      return NextResponse.json(
        { message: "Token invalid sau expirat" },
        { status: 401 }
      );
    }

    const { searchParams } = request.nextUrl;
    const page = searchParams.get("page") || "1";
    const limit = searchParams.get("limit") || "50";
    const from_date = searchParams.get("from_date") || "";
    const to_date = searchParams.get("to_date") || "";

    const params = new URLSearchParams({ page, limit });
    if (from_date) params.set("from_date", from_date);
    if (to_date) params.set("to_date", to_date);

    const webhookSecret = process.env.N8N_WEBHOOK_SECRET;
    const n8nResponse = await fetch(
      `${N8N_WEBHOOKS.ORDERS}?${params.toString()}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          "X-Partner-Id": String(payload.partner_id),
          ...(webhookSecret ? { "X-Webhook-Secret": webhookSecret } : {}),
        },
      }
    );

    if (!n8nResponse.ok) {
      throw new Error(`n8n Orders failed: ${n8nResponse.status}`);
    }

    const data = await n8nResponse.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("Orders error:", error);
    return NextResponse.json(
      { message: "Eroare la încărcarea comenzilor" },
      { status: 500 }
    );
  }
}
