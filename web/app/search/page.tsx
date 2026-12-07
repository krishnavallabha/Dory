import { Suspense } from "react";
import Link from "next/link";
import { listItems } from "@/lib/api";
import ItemList from "@/components/ItemList";

async function Results({ searchParams }: { searchParams: Promise<{ q?: string | string[] }> }) {
  const raw = (await searchParams).q;
  const q = (Array.isArray(raw) ? raw[0] : raw)?.trim().slice(0, 200) ?? "";
  if (!q) return <p className="empty">Type something to search.</p>;
  const items = await listItems({ q });
  return (
    <>
      <h1>Search</h1>
      <p className="sub">{items.length} found for “{q}”</p>
      <ItemList items={items} />
    </>
  );
}

export default function SearchPage({ searchParams }: PageProps<"/search">) {
  return (
    <main>
      <Link href="/" className="back">← All shelves</Link>
      <Suspense fallback={<p className="empty">Searching…</p>}>
        <Results searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
