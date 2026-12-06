// Server-only: the browser never calls the backend directly.
import "server-only";

const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export const TYPES = ["job", "hackathon", "movie", "video", "other"] as const;
export type ItemType = (typeof TYPES)[number];

export type Source = { id: number; kind: string; caption: string; creator: string; received_at: string };
export type Item = {
  id: number;
  url: string;
  type: ItemType | null;
  status: "queued" | "done";
  caption: string;
  creator: string;
  created_at: string;
  sources?: Source[];
};

export function isType(value: string): value is ItemType {
  return (TYPES as readonly string[]).includes(value);
}

// Only http(s) links are ever turned into clickable links.
export function safeHref(url: string): string | null {
  try {
    const { protocol } = new URL(url);
    return protocol === "http:" || protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

export class BackendDown extends Error {}

async function get(path: string): Promise<Response> {
  try {
    return await fetch(BACKEND + path, { cache: "no-store" });
  } catch {
    throw new BackendDown("Dory backend is not running");
  }
}

export async function listItems(params: { type?: string; q?: string } = {}): Promise<Item[]> {
  const query = new URLSearchParams();
  if (params.type) query.set("type", params.type);
  if (params.q) query.set("q", params.q);
  const response = await get(`/api/items?${query}`);
  if (!response.ok) throw new BackendDown(`Backend answered ${response.status}`);
  return response.json();
}

export async function getItem(id: string): Promise<Item | null> {
  if (!/^\d+$/.test(id)) return null;
  const response = await get(`/api/items/${id}`);
  if (response.status === 404) return null;
  if (!response.ok) throw new BackendDown(`Backend answered ${response.status}`);
  return response.json();
}
