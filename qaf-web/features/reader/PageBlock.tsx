interface Props {
  pageNum: number;
}

export function PageBlock({ pageNum }: Props) {
  return (
    <div
      data-page={pageNum}
      className="shadow-[0_6px_28px_rgba(0,0,0,0.4),0_2px_6px_rgba(0,0,0,0.2)] ring-1 ring-black/15"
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
    </div>
  );
}
