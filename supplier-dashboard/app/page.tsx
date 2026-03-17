import { redirect } from "next/navigation";
import { cookies } from "next/headers";
import { JWT_COOKIE_NAME } from "@/lib/constants";
import { verifyJWT } from "@/lib/auth";

export default async function Home() {
  const cookieStore = await cookies();
  const token = cookieStore.get(JWT_COOKIE_NAME)?.value;

  if (token) {
    const payload = await verifyJWT(token);
    if (payload) {
      redirect("/dashboard");
    }
  }

  redirect("/login");
}
