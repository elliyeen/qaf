"use client";
import { useState } from "react";
import { useReaderStore } from "./store";

interface Props {
  currentPage: number;
  onJump: (page: number) => void;
}

export function Toolbar({ currentPage, onJump }: Props) {
  const { fontSize, setFontSize, darkMode, toggleDarkMode } = useReaderStore();
  const [input, setInput] = useState("");

  function handleJump(e: React.FormEvent) {
    e.preventDefault();
    const n = parseInt(input, 10);
    if (n >= 1 && n <= 604) onJump(n);
    setInput("");
  }

  return (
    <header className="fixed top-0 inset-x-0 z-50 h-12 flex items-center justify-between px-5 gap-4 bg-stone-800 dark:bg-stone-950 border-b border-stone-700 dark:border-stone-800">

      {/* Logo */}
      <span className="font-quran text-xl leading-none text-stone-100 select-none" aria-label="Qaf">
        قاف
      </span>

      {/* Page jump */}
      <form onSubmit={handleJump} className="flex items-center gap-2" aria-label="Jump to page">
        <input
          type="number"
          min={1}
          max={604}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={String(currentPage)}
          className="w-14 text-center text-sm bg-stone-700 dark:bg-stone-800 text-stone-100 placeholder:text-stone-400 rounded px-2 py-0.5 border border-stone-600 dark:border-stone-700 focus:outline-none focus:ring-1 focus:ring-stone-400 [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
        />
        <span className="text-xs text-stone-400 tabular-nums">/ 604</span>
      </form>

      {/* Controls */}
      <div className="flex items-center gap-4">
        <button
          onClick={() => setFontSize(Math.max(1.5, fontSize - 0.25))}
          className="text-sm text-stone-400 hover:text-stone-100 transition-colors"
          aria-label="Zoom out"
        >
          A<sup>−</sup>
        </button>
        <button
          onClick={() => setFontSize(Math.min(5, fontSize + 0.25))}
          className="text-base font-medium text-stone-400 hover:text-stone-100 transition-colors"
          aria-label="Zoom in"
        >
          A<sup>+</sup>
        </button>
        <button
          onClick={toggleDarkMode}
          className="text-stone-400 hover:text-stone-100 transition-colors"
          aria-label={darkMode ? "Light mode" : "Dark mode"}
        >
          {darkMode ? "☀︎" : "☾"}
        </button>
      </div>
    </header>
  );
}
