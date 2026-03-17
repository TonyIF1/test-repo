import { NextRequest, NextResponse } from "next/server";
import { verifyJWT, signJWT, buildAuthCookie, getTokenFromCookie } from "@/lib/auth";
import { JWT_EXPIRY_HOURS, JWT_COOKIE_NAME } from "@/lib/constants";

export async function POST(request: NextRequest) {
  try {
    const cookieHeader = request.headers.get("cookie");
    const token = getTokenFromCookie(cookieHeader) || request.cookies.get(JWT_COOKIE_NAME)?.value;

    if (!token) {
      return NextResponse.json({ message: "Token lipsă" }, { status: 401 });
    }

    const payload = await verifyJWT(token);
    if (!payload) {
      return NextResponse.json(
        { message: "Token invalid sau expirat" },
        { status: 401 }
      );
    }

    // Issue new token
    const newToken = await signJWT({
      partner_id: payload.partner_id,
      display_name: payload.display_name,
    });

    const maxAge = JWT_EXPIRY_HOURS * 3600;

    const response = NextResponse.json({
      display_name: payload.display_name,
      partner_id: payload.partner_id,
      expires_at: Date.now() + maxAge * 1000,
    });

    response.headers.set("Set-Cookie", buildAuthCookie(newToken, maxAge));
    return response;
  } catch (error) {
    console.error("Refresh error:", error);
    return NextResponse.json(
      { message: "Eroare la reîmprospătarea sesiunii" },
      { status: 500 }
    );
  }
}
