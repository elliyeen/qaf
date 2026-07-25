import surahs from "@/lib/data/surahs.json";
import juzList from "@/lib/data/juz.json";

export type Surah = (typeof surahs)[number];
export type Juz = (typeof juzList)[number];

export { surahs, juzList };

/** Last surah whose starting page is <= the given page. */
export function surahForPage(page: number): Surah {
  let current = surahs[0];
  for (const s of surahs) {
    if (s.page > page) break;
    current = s;
  }
  return current;
}

/** Last juzʼ whose starting page is <= the given page. */
export function juzForPage(page: number): Juz {
  let current = juzList[0];
  for (const j of juzList) {
    if (j.page > page) break;
    current = j;
  }
  return current;
}
