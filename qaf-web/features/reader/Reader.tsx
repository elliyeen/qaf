"use client";
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useReaderStore } from "./store";
import { PageBlock } from "./PageBlock";
import { PageSpread } from "./PageSpread";
import { Toolbar } from "./Toolbar";
import { DarkModeSync } from "./DarkModeSync";

const TOTAL_PAGES = 604;

export function Reader({ initialPage = 1 }: { initialPage?: number }) {
  const { fontSize, currentPage, setCurrentPage } = useReaderStore();
  const [pages, setPages] = useState<number[]>([initialPage]);
  const sentinelRef = useRef<HTMLDivElement>(null);
  const nextRef = useRef(initialPage + 1);
  const loadingRef = useRef(false);

  useLayoutEffect(() => {
    loadingRef.current = false;
  }, [pages]);

  const loadNext = useCallback(() => {
    if (loadingRef.current) return;
    const next = nextRef.current;
    if (next > TOTAL_PAGES) return;
    loadingRef.current = true;
    setPages((prev) => [...prev, next]);
    nextRef.current = next + 1;
    setCurrentPage(next - 1);
  }, [setCurrentPage]);

  useEffect(() => {
    const sentinel = sentinelRef.current;
    if (!sentinel) return;
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) loadNext(); },
      { rootMargin: "800px" }
    );
    observer.observe(sentinel);
    return () => observer.disconnect();
  }, [loadNext]);

  const jumpTo = useCallback(
    (targetPage: number) => {
      const clamped = Math.min(Math.max(targetPage, 1), TOTAL_PAGES);
      setPages([clamped]);
      nextRef.current = clamped + 1;
      setCurrentPage(clamped);
      window.scrollTo({ top: 0, behavior: "instant" });
    },
    [setCurrentPage]
  );

  const goToPrevPage = useCallback(() => jumpTo(currentPage - 1), [jumpTo, currentPage]);
  const goToNextPage = useCallback(() => jumpTo(currentPage + 1), [jumpTo, currentPage]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.target instanceof HTMLElement && ["INPUT", "TEXTAREA"].includes(e.target.tagName)) return;
      // RTL book: ArrowLeft advances, ArrowRight goes back
      if (e.key === "ArrowLeft") goToNextPage();
      else if (e.key === "ArrowRight") goToPrevPage();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [goToNextPage, goToPrevPage]);

  // Pair consecutive pages into spreads for the two-page desktop view
  const spreads = useMemo((): [number, number | null][] => {
    const result: [number, number | null][] = [];
    for (let i = 0; i < pages.length; i += 2) {
      result.push([pages[i], pages[i + 1] ?? null]);
    }
    return result;
  }, [pages]);

  // A+/A- controls how wide the reading area is
  const spreadMaxW = Math.round((fontSize / 2.5) * 1080);
  const pageMaxW = Math.round((fontSize / 2.5) * 420);

  return (
    <>
      <DarkModeSync />
      <Toolbar currentPage={currentPage} onJump={jumpTo} />

      {/* Page-flip controls — RTL book: left arrow advances, right arrow goes back */}
      <button
        onClick={goToNextPage}
        disabled={currentPage >= TOTAL_PAGES}
        aria-label="Next page"
        className="fixed left-2 top-1/2 -translate-y-1/2 z-40 w-10 h-10 rounded-full bg-stone-800/80 dark:bg-stone-900/80 text-stone-100 text-lg flex items-center justify-center hover:bg-stone-700 disabled:opacity-30 disabled:pointer-events-none transition-colors"
      >
        ‹
      </button>
      <button
        onClick={goToPrevPage}
        disabled={currentPage <= 1}
        aria-label="Previous page"
        className="fixed right-2 top-1/2 -translate-y-1/2 z-40 w-10 h-10 rounded-full bg-stone-800/80 dark:bg-stone-900/80 text-stone-100 text-lg flex items-center justify-center hover:bg-stone-700 disabled:opacity-30 disabled:pointer-events-none transition-colors"
      >
        ›
      </button>

      <main className="pt-12 min-h-screen bg-stone-600 dark:bg-stone-950 transition-colors duration-200">

        {/* ── Desktop: two-page spread ─────────────────────────── */}
        <div className="hidden lg:block py-10 px-10 mx-auto" style={{ maxWidth: `${spreadMaxW}px` }}>
          {spreads.map(([l, r]) => (
            <div key={l} className="mb-10">
              <PageSpread left={l} right={r} />
              <p className="text-center text-[11px] font-mono text-stone-400 dark:text-stone-600 mt-2 select-none">
                {l}{r !== null ? ` · ${r}` : ""}
              </p>
            </div>
          ))}
        </div>

        {/* ── Mobile: single-page stack ─────────────────────────── */}
        <div className="lg:hidden py-8 px-4 flex flex-col gap-8 items-center">
          {pages.map((n) => (
            <div key={n} style={{ maxWidth: `${pageMaxW}px`, width: "100%" }}>
              <PageBlock pageNum={n} />
              <p className="text-center text-[11px] font-mono text-stone-400 dark:text-stone-600 mt-1.5 select-none">
                {n}
              </p>
            </div>
          ))}
        </div>

        {/* Infinite scroll sentinel */}
        {nextRef.current <= TOTAL_PAGES && (
          <div ref={sentinelRef} className="h-4" />
        )}
      </main>
    </>
  );
}
