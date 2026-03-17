import { NextRequest, NextResponse } from "next/server";
import { signJWT, buildAuthCookie } from "@/lib/auth";
import { N8N_WEBHOOKS, JWT_EXPIRY_HOURS } from "@/lib/constants";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { username, password } = body;

    if (!username || !password) {
      return NextResponse.json(
        { message: "Utilizatorul și parola sunt obligatorii" },
        { status: 400 }
      );
    }

    // Call n8n auth webhook
    const webhookSecret = process.env.N8N_WEBHOOK_SECRET;
    const n8nResponse = await fetch(N8N_WEBHOOKS.AUTH, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(webhookSecret ? { "X-Webhook-Secret": webhookSecret } : {}),
      },
      body: JSON.stringify({ username, password }),
    });

    if (n8nResponse.status === 401) {
      return NextResponse.json(
        { message: "Credențiale incorecte" },
        { status: 401 }
      );
    }

    if (!n8nResponse.ok) {
      throw new Error(`n8n auth failed: ${n8nResponse.status}`);
    }

    const authData = await n8nResponse.json();
    const { partner_id, display_name } = authData;

    if (!partner_id || !display_name) {
      return NextResponse.json(
        { message: "Eroare la autentificare" },
        { status: 500 }
      );
    }

    // Sign JWT
    const token = await signJWT({ partner_id, display_name });
    const maxAge = JWT_EXPIRY_HOURS * 3600;

    const response = NextResponse.json({
      display_name,
      partner_id,
      expires_at: Date.now() + maxAge * 1000,
    });

    response.headers.set("Set-Cookie", buildAuthCookie(token, maxAge));
    return response;
  } catch (error) {
    console.error("Login error:", error);
    return NextResponse.json(
      { message: "Eroare internă de server" },
      { status: 500 }
    );
  }
}
