import { SignJWT, jwtVerify } from "jose";
import { JWT_EXPIRY_HOURS, JWT_COOKIE_NAME } from "./constants";
import type { JWTPayload } from "./types";

function getJwtSecret(): Uint8Array {
  const secret = process.env.JWT_SECRET;
  if (!secret || secret.length < 32) {
    throw new Error("JWT_SECRET must be set and at least 32 characters long");
  }
  return new TextEncoder().encode(secret);
}

export async function signJWT(payload: Omit<JWTPayload, "exp" | "iat">): Promise<string> {
  const secret = getJwtSecret();
  const expiresAt = Math.floor(Date.now() / 1000) + JWT_EXPIRY_HOURS * 3600;

  return await new SignJWT({ ...payload })
    .setProtectedHeader({ alg: "HS256" })
    .setIssuedAt()
    .setExpirationTime(`${JWT_EXPIRY_HOURS}h`)
    .sign(secret);
}

export async function verifyJWT(token: string): Promise<JWTPayload | null> {
  try {
    const secret = getJwtSecret();
    const { payload } = await jwtVerify(token, secret);
    return payload as unknown as JWTPayload;
  } catch {
    return null;
  }
}

export function getTokenFromCookie(cookieHeader: string | null): string | null {
  if (!cookieHeader) return null;
  const cookies = cookieHeader.split(";").map((c) => c.trim());
  const tokenCookie = cookies.find((c) => c.startsWith(`${JWT_COOKIE_NAME}=`));
  if (!tokenCookie) return null;
  return tokenCookie.split("=").slice(1).join("=");
}

export function buildAuthCookie(token: string, maxAgeSeconds: number): string {
  return [
    `${JWT_COOKIE_NAME}=${token}`,
    "HttpOnly",
    "Path=/",
    "SameSite=Strict",
    process.env.NODE_ENV === "production" ? "Secure" : "",
    `Max-Age=${maxAgeSeconds}`,
  ]
    .filter(Boolean)
    .join("; ");
}

export function buildClearCookie(): string {
  return [
    `${JWT_COOKIE_NAME}=`,
    "HttpOnly",
    "Path=/",
    "SameSite=Strict",
    "Max-Age=0",
  ].join("; ");
}
