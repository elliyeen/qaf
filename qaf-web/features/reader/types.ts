export interface Ayah {
  id: number;
  surah_id: number;
  ayah_number: number;
  text_uthmani: string | null;
  page_id: number | null;
  juz_id: number | null;
}

export interface PageData {
  page: number;
  juz_id: number | null;
  ayahs: Ayah[];
}

export interface SurahMeta {
  id: number;
  name_ar: string;
  name_en: string;
  name_en_meaning: string;
  revelation_type: "makki" | "madani";
  ayah_count: number;
}
