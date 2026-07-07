import type { SurahMeta } from "./types";

const BISMILLAH = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ";

export function SurahHeader({ surah }: { surah: SurahMeta }) {
  const showBismillah = surah.id !== 1 && surah.id !== 9;
  return (
    <div className="my-10 text-center select-none">
      <div className="border-y border-border/50 py-4 px-8 inline-block min-w-64">
        <p className="font-quran text-3xl leading-relaxed text-foreground">
          {surah.name_ar}
        </p>
        <p className="text-xs text-muted-foreground mt-1 tracking-wide uppercase font-sans">
          {surah.name_en} &middot; {surah.ayah_count} verses &middot;{" "}
          {surah.revelation_type}
        </p>
      </div>
      {showBismillah && (
        <p className="font-quran text-2xl text-foreground/80 mt-6 leading-loose">
          {BISMILLAH}
        </p>
      )}
    </div>
  );
}
