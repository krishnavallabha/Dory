import { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { isType, listItems } from "@/lib/api";
import ItemList from "@/components/ItemList";

async function Shelf({ params }: { params: Promise<{ type: string }> }) {
  const { type } = await params;
  if (!isType(type)) notFound();
  const items = await listItems({ type });
  return (
    <>
      <h1 style={{ textTransform: "capitalize" }}>{type}</h1>
      <p className="sub">{items.length} saved</p>
      <ItemList items={items} />
    </>
  );
}

export default function ShelfPage({ params }: PageProps<"/shelf/[type]">) {
  return (
    <main>
      <Link href="/" className="back">← All shelves</Link>
      <Suspense fallback={<p className="empty">Loading…</p>}>
        <Shelf params={params} />
      </Suspense>
    </main>
  );
}
