"use client";
import { useEffect, useMemo, useState } from "react";
import { surahs, juzList, surahForPage, juzForPage } from "@/lib/mushaf-nav";

interface Props {
  open: boolean;
  onClose: () => void;
  onJump: (page: number) => void;
  currentPage: number;
}

type Tab = "surahs" | "juz";

export function NavDrawer({ open, onClose, onJump, currentPage }: Props) {
  const [tab, setTab] = useState<Tab>("surahs");
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!open) setQuery("");
  }, [open]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    if (open) window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  const activeSurah = surahForPage(currentPage).number;
  const activeJuz = juzForPage(currentPage).number;

  const filteredSurahs = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return surahs;
    return surahs.filter(
      (s) =>
        s.transliteration.toLowerCase().includes(q) ||
        s.translation.toLowerCase().includes(q) ||
        s.name.includes(query) ||
        String(s.number) === q
    );
  }, [query]);

  function jump(page: number) {
    onJump(page);
    onClose();
  }

  return (
    <>
      <div
        aria-hidden
        onClick={onClose}
        className={`fixed inset-0 z-[60] bg-black/30 backdrop-blur-[2px] transition-opacity duration-300 ${
          open ? "opacity-100" : "opacity-0 pointer-events-none"
        }`}
      />
      <aside
        role="dialog"
        aria-label="Chapter navigation"
        className={`fixed top-0 left-0 z-[70] h-full w-[310px] max-w-[85vw] flex flex-col bg-white dark:bg-zinc-900 border-r border-zinc-200 dark:border-zinc-800 shadow-2xl transition-transform duration-300 ease-out ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-4 h-14 border-b border-zinc-200 dark:border-zinc-800 shrink-0">
          <div className="flex items-baseline gap-2">
            <span className="font-quran text-xl text-amber-600 dark:text-amber-500 leading-none">قاف</span>
            <span className="text-xs text-zinc-500 tracking-wide">Qaf Mushaf</span>
          </div>
          <button
            onClick={onClose}
            aria-label="Close navigation"
            className="w-7 h-7 flex items-center justify-center rounded-full text-zinc-500 hover:text-zinc-900 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:text-zinc-100 dark:hover:bg-zinc-800 transition-colors"
          >
            ✕
          </button>
        </div>

        <div className="px-3 pt-3">
          <input
            autoFocus={open}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search surah…"
            className="w-full text-sm bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 rounded-lg px-3 py-2 border border-zinc-200 dark:border-zinc-700 focus:outline-none focus:ring-1 focus:ring-amber-600 focus:border-amber-600"
          />
        </div>

        <div className="flex gap-1 px-3 pt-3 pb-1 shrink-0">
          {(["surahs", "juz"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`flex-1 text-xs font-medium py-1.5 rounded-md transition-colors ${
                tab === t
                  ? "bg-amber-600 text-white"
                  : "text-zinc-500 hover:text-zinc-900 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:text-zinc-100 dark:hover:bg-zinc-800"
              }`}
            >
              {t === "surahs" ? "Suwar" : "Juzʼ"}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto px-1.5 pb-4 mt-1">
          {tab === "surahs" &&
            filteredSurahs.map((s) => (
              <button
                key={s.number}
                onClick={() => jump(s.page)}
                className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left transition-colors ${
                  s.number === activeSurah
                    ? "bg-amber-600/10 ring-1 ring-amber-600/30"
                    : "hover:bg-zinc-100 dark:hover:bg-zinc-800"
                }`}
              >
                <span className="w-6 shrink-0 text-[11px] text-zinc-400 tabular-nums text-center">
                  {s.number}
                </span>
                <span className="flex-1 min-w-0">
                  <span className="block text-sm text-zinc-900 dark:text-zinc-100 truncate">
                    {s.transliteration}
                  </span>
                  <span className="block text-[11px] text-zinc-500 truncate">
                    {s.translation} · {s.ayahs} āyahs
                  </span>
                </span>
                <span className="font-quran text-base text-zinc-700 dark:text-zinc-300 shrink-0">{s.name}</span>
                <span className="w-7 shrink-0 text-[11px] text-zinc-400 tabular-nums text-right">
                  {s.page}
                </span>
              </button>
            ))}

          {tab === "juz" &&
            juzList.map((j) => (
              <button
                key={j.number}
                onClick={() => jump(j.page)}
                className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left transition-colors ${
                  j.number === activeJuz
                    ? "bg-amber-600/10 ring-1 ring-amber-600/30"
                    : "hover:bg-zinc-100 dark:hover:bg-zinc-800"
                }`}
              >
                <span className="w-6 shrink-0 text-[11px] text-zinc-400 tabular-nums text-center">
                  {j.number}
                </span>
                <span className="flex-1 min-w-0">
                  <span className="block text-sm text-zinc-900 dark:text-zinc-100 truncate">Juzʼ {j.number}</span>
                  <span className="block text-[11px] text-zinc-500 truncate">
                    {j.surahName} · {j.ayah}
                  </span>
                </span>
                <span className="w-7 shrink-0 text-[11px] text-zinc-400 tabular-nums text-right">
                  {j.page}
                </span>
              </button>
            ))}
        </div>
      </aside>
    </>
  );
}
