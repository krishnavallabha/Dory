// Runs before every page: anyone without a valid login cookie is sent to /login.
// Saving actions check the cookie again themselves (lib/guard.ts), as the Next.js
// authentication guide advises, so this is not the only lock.
import { NextResponse, type NextRequest } from "next/server";
import { authConfig, COOKIE, verifyToken } from "@/lib/session";

export async function proxy(request: NextRequest) {
  const config = authConfig();
  if (config.mode === "open") return NextResponse.next();
  if (config.mode === "misconfigured") {
    return new NextResponse(`Dory website is locked: ${config.why}. See web/README.md.`, {
      status: 503,
      headers: { "Cache-Control": "no-store" },
    });
  }
  const signedIn = await verifyToken(request.cookies.get(COOKIE)?.value, config.secret, Date.now());
  const onLogin = request.nextUrl.pathname === "/login";
  if (signedIn) return onLogin ? NextResponse.redirect(new URL("/", request.url)) : NextResponse.next();
  return onLogin ? NextResponse.next() : NextResponse.redirect(new URL("/login", request.url));
}

export const config = {
  // Everything except Next's own static files and the icon.
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
