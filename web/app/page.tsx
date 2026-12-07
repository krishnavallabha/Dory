import { Suspense } from "react";
import Link from "next/link";
import { TYPES, listItems } from "@/lib/api";
import ItemList from "@/components/ItemList";

async function Shelves() {
  const items = await listItems();
  const unsorted = items.filter((item) => item.type === null);
  return (
    <>
      <div className="shelves">
        {TYPES.map((type) => (
          <Link key={type} href={`/shelf/${type}`} className="shelf">
            <b>{items.filter((item) => item.type === type).length}</b>
            <span>{type}</span>
          </Link>
        ))}
      </div>
      <h2>Unsorted</h2>
      {unsorted.length ? <ItemList items={unsorted} /> : <p className="empty">All sorted.</p>}
    </>
  );
}

export default function Home() {
  return (
    <main>
      <h1>Your shelves</h1>
      <p className="sub">Saved posts, sorted by what they are.</p>
      <Suspense fallback={<p className="empty">Loading…</p>}>
        <Shelves />
      </Suspense>
    </main>
  );
}
