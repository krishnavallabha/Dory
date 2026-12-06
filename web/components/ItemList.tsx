import Link from "next/link";
import type { Item } from "@/lib/api";

// Captions are rendered as plain text by React, never as HTML.
export default function ItemList({ items }: { items: Item[] }) {
  if (items.length === 0) return <p className="empty">Nothing here yet.</p>;
  return (
    <ul className="list">
      {items.map((item) => (
        <li key={item.id}>
          <Link href={`/item/${item.id}`}>
            <span className="cap">{item.caption.slice(0, 160) || item.url}</span>
            <span className="meta">
              {[item.creator, item.type ?? "unsorted"].filter(Boolean).join(" · ")}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
