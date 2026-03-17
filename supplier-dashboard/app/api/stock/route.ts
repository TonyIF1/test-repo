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

    const webhookSecret = process.env.N8N_WEBHOOK_SECRET;
    const n8nResponse = await fetch(N8N_WEBHOOKS.STOCK, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        "X-Partner-Id": String(payload.partner_id),
        ...(webhookSecret ? { "X-Webhook-Secret": webhookSecret } : {}),
      },
    });

    if (!n8nResponse.ok) {
      throw new Error(`n8n Stock failed: ${n8nResponse.status}`);
    }

    const data = await n8nResponse.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("Stock error:", error);
    return NextResponse.json(
      { message: "Eroare la încărcarea stocului" },
      { status: 500 }
    );
  }
}
