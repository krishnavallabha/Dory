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

export type ProviderCard = {
  slot: string;
  enabled: boolean;
  model: string;
  provider: string;
  models: string[];
  can_change_model: boolean;
};
export type Settings = {
  skills: string[];
  interests: string[];
  keywords: string[];
  auto_match: boolean;
  eligibility_notes: string;
  research_daily_limit: number;
  providers: ProviderCard[];
};

export async function getSettings(): Promise<Settings> {
  const response = await get("/api/settings");
  if (!response.ok) throw new BackendDown(`Backend answered ${response.status}`);
  return response.json();
}

// Returns an error message, or null when saved. Keys never pass through here.
export async function putSettings(settings: Omit<Settings, "providers"> & {
  providers: { slot: string; enabled: boolean; model: string }[];
}): Promise<string | null> {
  let response: Response;
  try {
    response = await fetch(BACKEND + "/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
      cache: "no-store",
    });
  } catch {
    return "Dory backend is not running";
  }
  if (response.ok) return null;
  const detail = await response.json().catch(() => null);
  return typeof detail?.detail === "string" ? detail.detail : "Could not save, check the values";
}
