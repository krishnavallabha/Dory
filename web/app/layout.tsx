import type { Metadata } from "next";
import Link from "next/link";
import { Instrument_Sans, Newsreader } from "next/font/google";
import { logout } from "./login/actions";
import "./globals.css";

const body = Instrument_Sans({ variable: "--font-body", subsets: ["latin"] });
const head = Newsreader({ variable: "--font-head", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Dory",
  description: "Everything you saved, sorted.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${body.variable} ${head.variable}`}>
      <body>
        <div className="wrap">
          <header className="top">
            <Link href="/" className="brand">Dory</Link>
            <Link href="/settings" className="meta">Settings</Link>
            <form action={logout}><button type="submit" className="meta linklike">Log out</button></form>
            <form action="/search" className="search" role="search">
              <input name="q" type="search" placeholder="Search saved posts" aria-label="Search saved posts" maxLength={200} />
              <button type="submit">Search</button>
            </form>
          </header>
          {children}
        </div>
      </body>
    </html>
  );
}
