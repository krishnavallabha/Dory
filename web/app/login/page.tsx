import { Suspense } from "react";
import { login } from "./actions";

const MESSAGES: Record<string, string> = {
  wrong: "That password is not right.",
  wait: "Too many wrong tries. Wait a little and try again.",
};

async function Notice({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const message = error ? MESSAGES[error] : undefined;
  return message ? <p className="notice bad" role="alert">{message}</p> : null;
}

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <main>
      <h1>Sign in</h1>
      <p className="sub">Dory is private. Enter the password from the website settings file.</p>
      <Suspense>
        <Notice searchParams={searchParams as Promise<{ error?: string }>} />
      </Suspense>
      <form action={login} className="stack">
        <label>Password
          <input name="password" type="password" autoComplete="current-password" maxLength={500} required autoFocus />
        </label>
        <div><button type="submit" className="primary">Sign in</button></div>
      </form>
    </main>
  );
}
