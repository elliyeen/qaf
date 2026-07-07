"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";

interface ReaderStore {
  currentPage: number;
  fontSize: number; // rem
  darkMode: boolean;
  setCurrentPage: (p: number) => void;
  setFontSize: (s: number) => void;
  toggleDarkMode: () => void;
}

export const useReaderStore = create<ReaderStore>()(
  persist(
    (set) => ({
      currentPage: 1,
      fontSize: 2.5,
      darkMode: false,
      setCurrentPage: (currentPage) => set({ currentPage }),
      setFontSize: (fontSize) => set({ fontSize }),
      toggleDarkMode: () => set((s) => ({ darkMode: !s.darkMode })),
    }),
    { name: "qaf-reader" }
  )
);
