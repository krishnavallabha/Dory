import { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getItem, safeHref } from "@/lib/api";

async function Detail({ params }: { params: Promise<{ id: string }> }) {
  const item = await getItem((await params).id);
  if (!item) notFound();
  const href = safeHref(item.url);
  return (
    <>
      <h1>{item.caption.slice(0, 80) || "Saved post"}</h1>
      <p className="sub">{item.type ?? "unsorted"}</p>
      <dl>
        <dt>Link</dt>
        <dd>
          {href ? (
            <a href={href} className="open" target="_blank" rel="noopener noreferrer">{item.url}</a>
          ) : (
            item.url
          )}
        </dd>
        <dt>Creator</dt>
        <dd>{item.creator || "unknown"}</dd>
        <dt>Caption</dt>
        <dd>{item.caption || "none"}</dd>
        <dt>Saved</dt>
        <dd>{item.created_at} UTC</dd>
      </dl>
      <h2>Sources</h2>
      <ul className="list">
        {item.sources?.map((source) => (
          <li key={source.id} style={{ padding: "12px 4px" }}>
            <span className="cap">{source.kind}</span>
            <span className="meta">{source.received_at} UTC</span>
          </li>
        ))}
      </ul>
    </>
  );
}

export default function ItemPage({ params }: PageProps<"/item/[id]">) {
  return (
    <main>
      <Link href="/" className="back">← All shelves</Link>
      <Suspense fallback={<p className="empty">Loading…</p>}>
        <Detail params={params} />
      </Suspense>
    </main>
  );
}
