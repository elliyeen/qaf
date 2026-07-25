"use client";
import { useEffect } from "react";
import { useReaderStore } from "./store";

export function DarkModeSync() {
  const darkMode = useReaderStore((s) => s.darkMode);
  useEffect(() => {
    const html = document.documentElement;
    if (darkMode) html.classList.add("dark");
    else html.classList.remove("dark");
  }, [darkMode]);
  return null;
}
