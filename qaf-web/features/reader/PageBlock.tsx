interface Props {
  pageNum: number;
}

export function PageBlock({ pageNum }: Props) {
  return (
    <div
      data-page={pageNum}
      className="relative shadow-[0_6px_28px_rgba(0,0,0,0.4),0_2px_6px_rgba(0,0,0,0.2)] ring-1 ring-black/15"
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`/pages/${String(pageNum).padStart(3, "0")}.webp`}
        alt={`Page ${pageNum}`}
        width={1275}
        height={1650}
        className="w-full h-auto block"
        loading="lazy"
        decoding="async"
      />
      <span className="absolute bottom-2 left-1/2 -translate-x-1/2 min-w-5 px-1.5 py-0.5 rounded-full bg-white/90 dark:bg-zinc-900/85 text-zinc-700 dark:text-zinc-200 text-[11px] font-mono tabular-nums text-center shadow ring-1 ring-black/10 dark:ring-white/10 select-none">
        {pageNum}
      </span>
    </div>
  );
}
