import type { PageData, SurahMeta } from "@/features/reader/types";

export async function fetchPage(page: number): Promise<PageData> {
  const res = await fetch(`/api/page/${page}`);
  if (!res.ok) throw new Error(`page ${page}: ${res.status}`);
  return res.json();
}

export async function fetchSurahMeta(surah: number): Promise<SurahMeta> {
  const res = await fetch(`/api/surah/${surah}`);
  if (!res.ok) throw new Error(`surah ${surah}: ${res.status}`);
  const { ayahs: _ayahs, ...meta } = await res.json();
  return meta as SurahMeta;
}
