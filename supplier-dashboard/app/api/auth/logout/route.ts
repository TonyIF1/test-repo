import { NextResponse } from "next/server";
import { buildClearCookie } from "@/lib/auth";

export async function POST() {
  const response = NextResponse.json({ message: "Deconectat cu succes" });
  response.headers.set("Set-Cookie", buildClearCookie());
  return response;
}
