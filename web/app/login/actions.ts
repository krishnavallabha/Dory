"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { authConfig, COOKIE, makeToken, samePassword, SESSION_SECONDS } from "@/lib/session";
import { createThrottle } from "@/lib/throttle";

const throttle = createThrottle();

export async function login(formData: FormData) {
  const config = authConfig();
  if (config.mode !== "login") redirect("/"); // open: nothing to log in to; locked: the proxy explains
  const now = Date.now();
  if (throttle.wait(now) > 0) redirect("/login?error=wait");

  const given = String(formData.get("password") ?? "").slice(0, 500);
  if (!(await samePassword(given, config.password))) {
    throttle.failed(now);
    redirect("/login?error=wrong");
  }
  throttle.succeeded();
  (await cookies()).set(COOKIE, await makeToken(config.secret, now), {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: SESSION_SECONDS,
  });
  redirect("/");
}

export async function logout() {
  (await cookies()).delete(COOKIE);
  redirect("/login");
}
