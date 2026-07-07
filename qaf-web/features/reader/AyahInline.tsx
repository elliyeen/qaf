import type { Ayah } from "./types";

function toArabicNumerals(n: number): string {
  return String(n).replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[parseInt(d)]);
}

export function AyahInline({ ayah }: { ayah: Ayah }) {
  if (!ayah.text_uthmani) return null;
  return (
    <span>
      {ayah.text_uthmani}
      {"\u00A0"}
      <span className="text-[0.55em] text-muted-foreground/70 font-sans not-italic">
        ﴿{toArabicNumerals(ayah.ayah_number)}﴾
      </span>
      {"\u00A0"}
    </span>
  );
}
