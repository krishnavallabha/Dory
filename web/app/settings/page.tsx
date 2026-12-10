import { Suspense } from "react";
import Link from "next/link";
import { getSettings } from "@/lib/api";
import { saveKeywords, saveProfile, saveProviders } from "./actions";

async function Forms({ searchParams }: { searchParams: Promise<{ saved?: string; error?: string }> }) {
  const [settings, status] = await Promise.all([getSettings(), searchParams]);
  return (
    <>
      {status.saved && <p className="notice ok" role="status">Saved.</p>}
      {status.error && <p className="notice bad" role="alert">{status.error.slice(0, 200)}</p>}

      <h2>AI providers</h2>
      <p className="sub">
        Dory tries them in this order and moves on when one is out or failing. Keys stay in
        your <code>.env</code> file.
      </p>
      <form action={saveProviders} className="cards">
        {settings.providers.map((p, i) => (
          <section key={p.slot} className="card">
            <input type="hidden" name="slot" value={p.slot} />
            <header className="card-head">
              <b>{i + 1}. {p.provider === "other" ? p.slot : p.provider}</b>
              <span className="meta">{p.slot}</span>
              <span className="spacer" />
              <button name="move" value={`${p.slot}:up`} disabled={i === 0} aria-label={`Move ${p.slot} up`}>↑</button>
              <button name="move" value={`${p.slot}:down`} disabled={i === settings.providers.length - 1} aria-label={`Move ${p.slot} down`}>↓</button>
            </header>
            <label className="row">
              <input type="checkbox" name={`enabled_${p.slot}`} defaultChecked={p.enabled} /> On
            </label>
            <label className="row">
              Model
              {p.can_change_model ? (
                <select name={`model_${p.slot}`} defaultValue={p.model}>
                  {p.models.map((m) => <option key={m} value={m}>{m}</option>)}
                </select>
              ) : (
                <>
                  <input type="hidden" name={`model_${p.slot}`} value={p.model} />
                  <span>{p.model} <span className="meta">(change in .env)</span></span>
                </>
              )}
            </label>
          </section>
        ))}
        {settings.providers.length === 0 && (
          <p className="notice">No provider has a key in <code>.env</code> yet.</p>
        )}
        <div><button type="submit" className="primary">Save providers</button></div>
      </form>

      <h2>About you</h2>
      <p className="sub">Used to pick and check jobs and hackathons. Stored only on this computer.</p>
      <form action={saveProfile} className="stack">
        <label>Skills <span className="meta">(comma separated)</span>
          <input name="skills" defaultValue={settings.skills.join(", ")} maxLength={2000} />
        </label>
        <label>Interests <span className="meta">(comma separated)</span>
          <input name="interests" defaultValue={settings.interests.join(", ")} maxLength={2000} />
        </label>
        <label>Eligibility details <span className="meta">(degree, year, location, anything that decides if you qualify)</span>
          <textarea name="eligibility_notes" rows={4} maxLength={2000} defaultValue={settings.eligibility_notes} />
        </label>
        <label>Research limit per day
          <input name="research_daily_limit" type="number" min={0} max={50} defaultValue={settings.research_daily_limit} />
        </label>
        <div><button type="submit" className="primary">Save profile</button></div>
      </form>

      <h2>Auto-saving reels</h2>
      <p className="sub">
        The browser extension can save a reel by itself when its caption has one of these words
        (your interests count too). It only reads the page, never scrolls or clicks. Changes
        reach open Instagram tabs within a minute. It only checks the reel a page was first
        opened on: it never guesses a caption, so reels you scroll to afterwards are not saved.
      </p>
      <form action={saveKeywords} className="stack">
        <label className="row">
          <input type="checkbox" name="auto_match" defaultChecked={settings.auto_match} /> Save matching reels automatically
        </label>
        <label>Keywords <span className="meta">(comma separated, whole words, e.g. hackathon, internship)</span>
          <input name="keywords" defaultValue={settings.keywords.join(", ")} maxLength={2000} />
        </label>
        <div><button type="submit" className="primary">Save keywords</button></div>
      </form>
    </>
  );
}

export default function SettingsPage({ searchParams }: PageProps<"/settings">) {
  return (
    <main>
      <Link href="/" className="back">← All shelves</Link>
      <h1>Settings</h1>
      <Suspense fallback={<p className="empty">Loading…</p>}>
        <Forms searchParams={searchParams as Promise<{ saved?: string; error?: string }>} />
      </Suspense>
    </main>
  );
}
