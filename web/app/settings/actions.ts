"use server";

import { redirect } from "next/navigation";
import { getSettings, putSettings } from "@/lib/api";
import { requireOwner } from "@/lib/guard";

const list = (value: FormDataEntryValue | null) =>
  String(value ?? "").split(/[,\n]/).map((s) => s.trim()).filter(Boolean);

function back(error: string | null): never {
  redirect(error ? `/settings?error=${encodeURIComponent(error)}` : "/settings?saved=1");
}

function plain(settings: Awaited<ReturnType<typeof getSettings>>) {
  return {
    skills: settings.skills,
    interests: settings.interests,
    keywords: settings.keywords,
    auto_match: settings.auto_match,
    eligibility_notes: settings.eligibility_notes,
    research_daily_limit: settings.research_daily_limit,
    providers: settings.providers.map(({ slot, enabled, model }) => ({ slot, enabled, model })),
  };
}

export async function saveProfile(formData: FormData) {
  await requireOwner();
  const current = plain(await getSettings());
  const raw = String(formData.get("research_daily_limit") ?? "").trim();
  // Number("") is 0, which would turn research off, so an empty box keeps the current value.
  const limit = raw === "" ? current.research_daily_limit : Number(raw);
  back(
    await putSettings({
      ...current,
      skills: list(formData.get("skills")),
      interests: list(formData.get("interests")),
      eligibility_notes: String(formData.get("eligibility_notes") ?? ""),
      research_daily_limit: Number.isInteger(limit) ? limit : current.research_daily_limit,
    }),
  );
}

export async function saveProviders(formData: FormData) {
  await requireOwner();
  const current = plain(await getSettings());
  const slots = formData.getAll("slot").map(String);
  const known = new Set(current.providers.map((p) => p.slot));
  let providers = slots
    .filter((slot) => known.has(slot))
    .map((slot) => ({
      slot,
      enabled: formData.get(`enabled_${slot}`) === "on",
      model: String(formData.get(`model_${slot}`) ?? ""),
    }));
  // A "move" button sends "LLM_2:up" or "LLM_1:down".
  const [slot, direction] = String(formData.get("move") ?? "").split(":");
  const at = providers.findIndex((p) => p.slot === slot);
  const to = direction === "up" ? at - 1 : direction === "down" ? at + 1 : at;
  if (at >= 0 && to >= 0 && to < providers.length) {
    providers = providers.slice();
    [providers[at], providers[to]] = [providers[to], providers[at]];
  }
  back(await putSettings({ ...current, providers }));
}

export async function saveKeywords(formData: FormData) {
  const current = plain(await getSettings());
  back(
    await putSettings({
      ...current,
      keywords: list(formData.get("keywords")),
      auto_match: formData.get("auto_match") === "on",
    }),
  );
}
