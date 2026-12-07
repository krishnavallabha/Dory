"use client";

export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <main>
      <h1>Can’t reach Dory</h1>
      <p className="notice">
        The backend is not answering. Start it from <code>backend/</code> with{" "}
        <code>uvicorn app.main:app</code>, then try again.
      </p>
      <p><button onClick={reset} className="open" style={{ background: "none", border: 0, font: "inherit", cursor: "pointer" }}>Try again</button></p>
    </main>
  );
}
