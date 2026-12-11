// Call first in every server action that changes something.
import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { authConfig, COOKIE, verifyToken } from "@/lib/session";

export async function requireOwner(): Promise<void> {
  const config = authConfig();
  if (config.mode === "open") return;
  if (config.mode === "login") {
    const token = (await cookies()).get(COOKIE)?.value;
    if (await verifyToken(token, config.secret, Date.now())) return;
  }
  redirect("/login");
}
