interface Props {
  left: number;
  right: number | null;
}

function Page({ num }: { num: number }) {
  return (
    <div className="relative">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`/pages/${String(num).padStart(3, "0")}.webp`}
        alt={`Page ${num}`}
        width={1275}
        height={1650}
        className="w-full h-auto block"
        loading="lazy"
        decoding="async"
      />
      <span className="absolute bottom-2 left-1/2 -translate-x-1/2 min-w-5 px-1.5 py-0.5 rounded-full bg-white/90 dark:bg-zinc-900/85 text-zinc-700 dark:text-zinc-200 text-[11px] font-mono tabular-nums text-center shadow ring-1 ring-black/10 dark:ring-white/10 select-none">
        {num}
      </span>
    </div>
  );
}

export function PageSpread({ left, right }: Props) {
  return (
    <div className="flex shadow-[0_12px_48px_rgba(0,0,0,0.45),0_3px_10px_rgba(0,0,0,0.25)] ring-1 ring-black/20">
      {/* Left page */}
      <div className="flex-1 overflow-hidden">
        <Page num={left} />
      </div>

      {/* Spine — gradient shadow suggesting page depth */}
      <div className="w-[3px] flex-shrink-0 bg-gradient-to-r from-black/30 via-black/10 to-transparent" />

      {/* Right page or blank verso */}
      <div className="flex-1 overflow-hidden">
        {right !== null ? (
          <Page num={right} />
        ) : (
          <div className="w-full bg-white" style={{ aspectRatio: "1275/1650" }} />
        )}
      </div>
    </div>
  );
}
