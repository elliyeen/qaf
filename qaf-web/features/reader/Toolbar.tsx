"use client";
import { useState } from "react";
import { useReaderStore } from "./store";
import { NavDrawer } from "./NavDrawer";
import { surahForPage, juzForPage } from "@/lib/mushaf-nav";

interface Props {
  currentPage: number;
  onJump: (page: number) => void;
}

export function Toolbar({ currentPage, onJump }: Props) {
  const { fontSize, setFontSize, darkMode, toggleDarkMode } = useReaderStore();
  const [input, setInput] = useState("");
  const [drawerOpen, setDrawerOpen] = useState(false);

  const surah = surahForPage(currentPage);
  const juz = juzForPage(currentPage);

  function handleJump(e: React.FormEvent) {
    e.preventDefault();
    const n = parseInt(input, 10);
    if (n >= 1 && n <= 604) onJump(n);
    setInput("");
  }

  return (
    <>
      <header className="fixed top-0 inset-x-0 z-50 h-12 flex items-center gap-3 px-3 sm:px-5 bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800">
        {/* Chapters drawer trigger */}
        <button
          onClick={() => setDrawerOpen(true)}
          aria-label="Open chapter navigation"
          className="shrink-0 w-8 h-8 -ml-1 flex items-center justify-center rounded-md text-zinc-500 hover:text-zinc-900 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:text-zinc-100 dark:hover:bg-zinc-800 transition-colors"
        >
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden>
            <path d="M2 4.5h14M2 9h14M2 13.5h14" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
          </svg>
        </button>

        {/* Logo */}
        <span className="hidden sm:inline font-quran text-xl leading-none text-zinc-900 dark:text-zinc-100 select-none shrink-0" aria-label="Qaf">
          قاف
        </span>

        {/* Live surah / juzʼ context — the orientation cue */}
        <button
          onClick={() => setDrawerOpen(true)}
          className="min-w-0 flex-1 flex items-baseline gap-1.5 text-left group"
        >
          <span className="text-sm font-medium text-zinc-900 dark:text-zinc-100 truncate group-hover:text-amber-600 dark:group-hover:text-amber-400 transition-colors">
            {surah.transliteration}
          </span>
          <span className="hidden sm:inline text-[11px] text-zinc-400 dark:text-zinc-500 shrink-0">
            Juzʼ {juz.number}
          </span>
        </button>

        {/* Page jump */}
        <form onSubmit={handleJump} className="flex items-center gap-1.5 shrink-0" aria-label="Jump to page">
          <input
            type="number"
            min={1}
            max={604}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={String(currentPage)}
            className="w-12 text-center text-sm bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 rounded px-1.5 py-0.5 border border-zinc-200 dark:border-zinc-700 focus:outline-none focus:ring-1 focus:ring-amber-600 [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
          />
          <span className="text-xs text-zinc-400 dark:text-zinc-500 tabular-nums">/604</span>
        </form>

        {/* Controls */}
        <div className="flex items-center gap-3 sm:gap-4 shrink-0">
          <button
            onClick={() => setFontSize(Math.max(1.5, fontSize - 0.25))}
            className="text-sm text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 transition-colors"
            aria-label="Zoom out"
          >
            A<sup>−</sup>
          </button>
          <button
            onClick={() => setFontSize(Math.min(5, fontSize + 0.25))}
            className="text-base font-medium text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 transition-colors"
            aria-label="Zoom in"
          >
            A<sup>+</sup>
          </button>
          <button
            onClick={toggleDarkMode}
            className="text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 transition-colors"
            aria-label={darkMode ? "Light mode" : "Dark mode"}
          >
            {darkMode ? "☀︎" : "☾"}
          </button>
        </div>
      </header>

      <NavDrawer
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        onJump={onJump}
        currentPage={currentPage}
      />
    </>
  );
}
