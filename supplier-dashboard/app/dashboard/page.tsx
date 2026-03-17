import { cookies } from "next/headers";
import { verifyJWT } from "@/lib/auth";
import { JWT_COOKIE_NAME } from "@/lib/constants";
import { DashboardOverview } from "./overview-client";

export default async function DashboardPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get(JWT_COOKIE_NAME)?.value;
  const payload = token ? await verifyJWT(token) : null;

  return <DashboardOverview displayName={payload?.display_name || "Furnizor"} />;
}
