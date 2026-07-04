#!/usr/bin/env python3
"""Pilot step 1-4 (TEST_CASE.md): extract per-word color classes from the PDF.

The ground-truth PDF (data/reference/khalaf-an-hamzah.pdf, islamweb) is
TYPESET, not scanned: its text layer carries exact glyph geometry and fill
colors, so extraction reads the vector layer directly instead of the raster
ΔE clustering TEST_CASE.md planned for a scan (method change recorded in
RESULTS.md; the raster path remains the fallback for scanned editions).
Glyph ENCODING is legacy/non-Unicode (unreadable), so words are identified
purely by geometry + reading order and aligned against word_layout — the
"no OCR" alignment TEST_CASE.md prescribes.

Page mapping: pdf_index = mushaf_page - 1 (verified on 1/562/582 landmarks).

Word segmentation: glyphs are grouped into visual lines by y-clustering,
ordered RTL, split into words at the text layer's own space characters, then
boxes whose x-ranges overlap >=60% of the smaller box are merged (ayah-number
digits sit inside their ۝ medallion and sometimes carry a stray space).

Surah-start furniture (title line, ayah-count line, and — on pages other
than 1, where the basmalah is not an ayah — the basmalah line) is skipped
via HEADER_SKIP, then the remaining token count must equal word_layout's
count for the page EXACTLY, or the page fails alignment (Table 1 gate).

Colors: five legend classes pinned from the footer legend dots; glyph fills
are matched nearest-neighbor in RGB with tolerance (the source itself is
±1/channel inconsistent, e.g. ishmam F26622 text vs F26722 legend dot).
Any body color outside {black, legend×5} is reported as unknown — loudly.

Outputs per page N: reports/pilot/extract-N.json, overlay-N.png (word boxes +
color flags), crops/N-*.png (every colored word, for the adjudication queue).
Read-only on qaf.db and the PDF. Exit 0 only if all pages pass alignment.
"""
import json, sqlite3, sys, time
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parent.parent.parent
PDF = ROOT / "data/reference/khalaf-an-hamzah.pdf"
DB = f"file:{ROOT}/qaf.db?mode=ro"
OUT = ROOT / "reports/pilot"

PAGES = [1, 562, 582]
BODY = dict(y_lo=90, y_hi=680, x_lo=80, x_hi=532)
BLACK = 0x231F20
LEGEND = {  # pinned from footer legend dots, RTL label order
    "hafs_diff": (0xB9, 0x52, 0x9F),   # الكلمة المخالفة لحفص
    "idgham":    (0x39, 0x53, 0xA4),   # الإدغام
    "imalah":    (0xED, 0x20, 0x24),   # الإمالة (verified at 600dpi: legend-zoom.png)
    "sakt":      (0x33, 0xC6, 0xF4),   # السكت
    "ishmam":    (0xF2, 0x67, 0x22),   # إشمام الصاد صوت الزاي
}
COLOR_TOL = 40  # max RGB distance to accept a legend class
# lines of page furniture to skip before mushaf text begins
HEADER_SKIP = {1: 2, 562: 3, 582: 3}  # title, count (+ basmalah off page 1)

# R5 REALIZED: the islamweb edition re-flows text within surahs, so PDF page
# N does not always hold QPC page N's ayah range (it re-syncs at surah/juz
# boundaries). Pinned from visual evidence: PDF p562 ends at 67:10 ۝١٠
# (probe-pdf561.png) and PDF p563 opens at 67:11 (probe-pdf562.png), while
# QPC p562 = 67:1-12. Pages 1 and 582 match their QPC ranges.
PDF_CONTENT = {562: ((67, 1), (67, 10))}

# Manual anchors (TEST_CASE.md mitigation for typeset-flow drift): tokens per
# PDF body row, counted by eye from reports/pilot/row-{page}-{row}.png and
# the annotated debug overlay for page 1. Residual merge/split resolution is
# constrained to each row, which removes cross-row label drift entirely.
ROW_TOKENS = {
    1: [5, 8, 9, 8, 6],
    562: [14, 13, 15, 13, 10, 14, 15, 18, 15],
    582: [14, 14, 13, 12, 14, 13, 13, 15, 13, 12, 2],
}

# Adjudicated residuals where gap rank ties (justified rows space everything
# 3.26-3.40pt): {page: [(row_1based, box_index)]} merges box_index into its
# right neighbor. 562 row 9: ضَلَـٰلٍ renders as two fragments (b00+b01) — the
# proof is the color anchors (idghām blue lands on كَبِيرٍ's tanwīn box and on
# وَقَالُوا۟'s waw box only under this merge) plus the width profile of every
# downstream box matching its token. Crops: reports/pilot/tie562r9-*.png.
FORCED_MERGES = {562: [(9, 1)]}


def rgb(color_int):
    return ((color_int >> 16) & 255, (color_int >> 8) & 255, color_int & 255)


def classify(color_int):
    if color_int == BLACK:
        return "black", 0
    r, g, b = rgb(color_int)
    best, dist = None, 10 ** 9
    for name, (lr, lg, lb) in LEGEND.items():
        d = ((r - lr) ** 2 + (g - lg) ** 2 + (b - lb) ** 2) ** 0.5
        if d < dist:
            best, dist = name, d
    return (best, dist) if dist <= COLOR_TOL else (f"UNKNOWN#{color_int:06X}", dist)


def page_rows(page, y_tol=6):
    """Visual text rows: rawdict 'line' fragments clustered by top-y.

    The typesetter emits many small line fragments per visual row, but their
    bbox tops agree within a couple of points inside one row and rows are
    ~25pt apart — far cleaner than clustering raw glyph tops, whose spread
    (tall letters vs low marks) exceeds the row pitch on dense pages.
    """
    frags = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            glyphs = []
            for s in l["spans"]:
                for ch in s["chars"]:
                    x0, y0, x1, y1 = ch["bbox"]
                    if not (BODY["y_lo"] < y0 < BODY["y_hi"]
                            and BODY["x_lo"] < x0 and x1 < BODY["x_hi"]):
                        continue
                    glyphs.append(dict(x0=x0, y0=y0, x1=x1, y1=y1,
                                       c=ch["c"], color=s["color"]))
            if glyphs:
                frags.append((l["bbox"][1], glyphs))
    frags.sort(key=lambda f: f[0])
    rows, cur, cury = [], [], None
    for top, glyphs in frags:
        if cury is None or top - cury <= y_tol:
            cur.append(glyphs)
            cury = top if cury is None else max(cury, top)
        else:
            rows.append(cur)
            cur, cury = [glyphs], top
    if cur:
        rows.append(cur)
    return rows  # each row = list of fragments, each fragment = glyph list


def segment_page(rows, n_tokens, row_tokens=None, forced=None):
    """Hybrid segmentation trusting the typesetter's own word separations.

    Boundaries in confidence order:
      1. fragment boundaries + space characters (the typesetter separates
         words as distinct line fragments on dense pages, spaces elsewhere);
      2. containment-merge: boxes nested in a neighbor's x-range join it
         (ayah digits inside their ۝ medallion);
      3. zero-width boxes (hovering waqf/saktah marks have no x-advance)
         attach to the word they follow (their right neighbor);
      4. the residual count difference vs the DB token count is closed by
         gap rank: over-count -> merge the smallest inter-box gaps,
         under-count -> split at the largest intra-box glyph gaps. Both are
         logged with their safety margin; the page flags itself ambiguous
         if a chosen gap is not strictly separated from the rejected pool.

    Returns (list of (row_idx, glyphs) in reading order, log) or (None, msg).
    """
    span = lambda wd: (min(g["x0"] for g in wd), max(g["x1"] for g in wd))
    rows_words = []
    for row in rows:
        words = []
        for frag in sorted(row, key=lambda f: -max(g["x1"] for g in f)):
            w = []
            for g in sorted(frag, key=lambda g: -g["x1"]):
                if g["c"] == " ":
                    if w:
                        words.append(w)
                        w = []
                else:
                    w.append(g)
            if w:
                words.append(w)
        merged = []
        for wd in words:                      # step 2: containment
            if merged:
                a0, a1 = span(merged[-1])
                b0, b1 = span(wd)
                overlap = min(a1, b1) - max(a0, b0)
                if min(a1 - a0, b1 - b0) > 0 and \
                        overlap > 0.6 * min(a1 - a0, b1 - b0):
                    merged[-1].extend(wd)
                    continue
            merged.append(wd)
        attached = []
        for wd in merged:                     # step 3: zero-width marks
            x0, x1 = span(wd)
            if x1 - x0 < 1.0 and attached:
                attached[-1].extend(wd)
            else:
                attached.append(wd)
        if attached:
            rows_words.append(attached)

    if row_tokens is not None:
        if len(row_tokens) != len(rows_words):
            return None, (f"pinned {len(row_tokens)} rows but detected "
                          f"{len(rows_words)}")
        if sum(row_tokens) != n_tokens:
            return None, (f"pinned row tokens sum {sum(row_tokens)} != "
                          f"expected {n_tokens}")
        row_plans = list(zip(rows_words, row_tokens))
    else:
        return None, "no pinned ROW_TOKENS for this page — pin before running"

    flat, row_logs = [], []
    for ri, (row, want) in enumerate(row_plans):
        boxes = [list(wd) for wd in row]
        for fr, fb in sorted(forced or [], key=lambda t: -t[1]):
            if fr == ri + 1:
                boxes[fb - 1].extend(boxes[fb])
                del boxes[fb]
        delta = len(boxes) - want
        rlog = dict(row=ri + 1, boxes=len(boxes), want=want)
        if delta > 0:  # merge smallest inter-box gaps in this row
            gaps = sorted(
                (span(boxes[i - 1])[0] - span(boxes[i])[1], i)
                for i in range(1, len(boxes)))
            chosen, rejected = gaps[:delta], gaps[delta:]
            rlog.update(action="merge",
                        max_chosen_gap=round(max(g for g, _ in chosen), 2),
                        min_rejected_gap=round(min(g for g, _ in rejected), 2)
                        if rejected else None,
                        ambiguous=bool(rejected) and
                        max(g for g, _ in chosen) >= min(g for g, _ in rejected))
            for _, i in sorted(chosen, key=lambda t: -t[1]):
                boxes[i - 1].extend(boxes[i])
                del boxes[i]
        elif delta < 0:  # split at largest intra-box glyph gaps in this row
            cands = []
            for bi, wd in enumerate(boxes):
                gs = sorted(wd, key=lambda g: -g["x1"])
                run_x0 = gs[0]["x0"]
                for i in range(1, len(gs)):
                    cands.append((run_x0 - gs[i]["x1"], bi, i))
                    run_x0 = min(run_x0, gs[i]["x0"])
            cands.sort(key=lambda c: -c[0])
            chosen, rejected = cands[:-delta], cands[-delta:]
            rlog.update(action="split",
                        min_chosen_gap=round(min(c[0] for c in chosen), 2),
                        max_rejected_gap=round(max(c[0] for c in rejected), 2)
                        if rejected else None,
                        ambiguous=bool(rejected) and
                        min(c[0] for c in chosen) <= max(c[0] for c in rejected))
            by_box = {}
            for _, bi, i in chosen:
                by_box.setdefault(bi, set()).add(i)
            out = []
            for bi, wd in enumerate(boxes):
                if bi not in by_box:
                    out.append(wd)
                    continue
                gs = sorted(wd, key=lambda g: -g["x1"])
                cur = []
                for i, g in enumerate(gs):
                    if i in by_box[bi] and cur:
                        out.append(cur)
                        cur = []
                    cur.append(g)
                if cur:
                    out.append(cur)
            boxes = out
        else:
            rlog.update(action="none", ambiguous=False)
        if len(boxes) != want:
            return None, f"row {ri + 1} ended at {len(boxes)} != {want}"
        row_logs.append(rlog)
        flat.extend((ri, wd) for wd in boxes)

    log = dict(rows=row_logs,
               ambiguous=any(r.get("ambiguous") for r in row_logs))
    if len(flat) != n_tokens:
        return None, f"segmentation ended at {len(flat)} != {n_tokens}"
    return flat, log


def to_words(row):
    """Words in RTL order: fragment boundaries and space characters both
    delimit words (dense pages carry no space glyphs — the typesetter
    separates words as distinct line fragments instead); then boxes whose
    x-ranges overlap are merged (ayah digits inside their ۝ medallion)."""
    words = []
    for frag in sorted(row, key=lambda f: -max(g["x1"] for g in f)):
        w = []
        for g in sorted(frag, key=lambda g: -g["x1"]):
            if g["c"] == " ":
                if w:
                    words.append(w)
                    w = []
            else:
                w.append(g)
        if w:
            words.append(w)

    def span(wd):
        return min(g["x0"] for g in wd), max(g["x1"] for g in wd)

    merged = []
    for wd in words:
        if merged:
            a0, a1 = span(merged[-1])
            b0, b1 = span(wd)
            overlap = min(a1, b1) - max(a0, b0)
            if overlap > 0.6 * min(a1 - a0, b1 - b0):
                merged[-1].extend(wd)
                continue
        merged.append(wd)

    # Hovering annotation marks (waqf signs, saktah) come out as their own
    # tiny fragments with ~0pt gaps on BOTH sides — attach them to the word
    # they follow (their right neighbor in RTL) before any gap-based merging.
    # Every real token (word, medallion) is >= 8pt wide; marks are < 4pt.
    attached = []
    for wd in merged:
        x0, x1 = span(wd)
        if x1 - x0 < 5 and len(wd) <= 2 and attached:
            attached[-1].extend(wd)
        else:
            attached.append(wd)
    return attached


def count_merge(rows_words, expected_n):
    """Reduce len(all words) to expected_n by merging across the smallest
    intra-row gaps (split ligature runs sit ~0-3pt apart; true word gaps
    ~4-6pt). The DB token count per page is exact, so the merge count is
    known; every merge and the safety margin are reported for audit.
    Returns (flat word list, merge_log) or (None, reason) if under-split."""
    flat, gaps = [], []   # flat: [row_idx, glyphs]; gaps: (gap_pt, flat_index)
    for ri, row in enumerate(rows_words):
        for j, wd in enumerate(row):
            if j > 0:
                prev_x0 = min(g["x0"] for g in row[j - 1])
                cur_x1 = max(g["x1"] for g in wd)
                gaps.append((prev_x0 - cur_x1, len(flat)))
            flat.append([ri, wd])
    n_merges = len(flat) - expected_n
    if n_merges < 0:
        return None, f"under-split: {len(flat)} boxes < {expected_n} tokens"
    if n_merges == 0:
        return flat, dict(merges=[], margin=None)
    chosen = sorted(gaps)[:n_merges]
    kept = sorted(gaps)[n_merges:]
    log = dict(
        merges=[dict(gap=round(g, 2), at=i) for g, i in sorted(chosen, key=lambda t: t[1])],
        max_merged_gap=round(max(g for g, _ in chosen), 2),
        min_kept_gap=round(min(g for g, _ in kept), 2) if kept else None,
        ambiguous=bool(kept) and max(g for g, _ in chosen) >= min(g for g, _ in kept))
    drop = sorted((i for _, i in chosen), reverse=True)
    for i in drop:
        flat[i - 1][1].extend(flat[i][1])
        del flat[i]
    return flat, log


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "crops").mkdir(exist_ok=True)
    doc = fitz.open(PDF)
    db = sqlite3.connect(DB, uri=True)
    all_pass, results = True, {}

    for mushaf_page in PAGES:
        t0 = time.time()
        page = doc[mushaf_page - 1]
        if mushaf_page in PDF_CONTENT:
            (s0, a0), (s1, a1) = PDF_CONTENT[mushaf_page]
            expected = db.execute(
                "SELECT surah, ayah, position, char_type, text FROM word_layout "
                "WHERE (surah > ? OR (surah = ? AND ayah >= ?)) "
                "  AND (surah < ? OR (surah = ? AND ayah <= ?)) "
                "ORDER BY surah, ayah, position",
                (s0, s0, a0, s1, s1, a1)).fetchall()
        else:
            expected = db.execute(
                "SELECT surah, ayah, position, char_type, text FROM word_layout "
                "WHERE page=? ORDER BY line, surah, ayah, position",
                (mushaf_page,)).fetchall()

        lines = [r for r in page_rows(page)
                 if any(g["c"] != " " for f in r for g in f)]
        body_lines = lines[HEADER_SKIP.get(mushaf_page, 0):]
        flat, merge_log = segment_page(body_lines, len(expected),
                                       ROW_TOKENS.get(mushaf_page),
                                       FORCED_MERGES.get(mushaf_page))
        aligned = flat is not None and len(flat) == len(expected) \
            and not (isinstance(merge_log, dict) and merge_log.get("ambiguous"))
        all_pass &= aligned
        if flat is None:
            print(f"page {mushaf_page}: ALIGN FAIL — {merge_log}")
            results[mushaf_page] = dict(
                expected_tokens=len(expected), alignment="FAIL",
                reason=merge_log)
            continue

        boxes = []
        for ri, wd in flat:
            colors = {}
            for g in wd:
                cls, dist = classify(g["color"])
                if cls != "black":
                    colors.setdefault(cls, 0)
                    colors[cls] += 1
            boxes.append(dict(
                pdf_line=ri + 1,
                x0=min(g["x0"] for g in wd), y0=min(g["y0"] for g in wd),
                x1=max(g["x1"] for g in wd), y1=max(g["y1"] for g in wd),
                n_glyphs=len(wd), colors=colors))

        # pair PDF boxes with expected tokens in reading order
        pairs = []
        for i, box in enumerate(boxes):
            exp = expected[i] if i < len(expected) else None
            pairs.append(dict(
                index=i, box=box,
                token=None if exp is None else dict(
                    surah=exp[0], ayah=exp[1], position=exp[2],
                    char_type=exp[3], text=exp[4])))

        # overlay for the visual audit
        for i, box in enumerate(boxes):
            r = fitz.Rect(box["x0"], box["y0"], box["x1"], box["y1"])
            hot = bool(box["colors"])
            page.draw_rect(r, color=(1, 0, 0) if hot else (0, 0.55, 0),
                           width=1.0 if hot else 0.4)
        page.get_pixmap(dpi=200).save(OUT / f"overlay-{mushaf_page}.png")

        # crops of every colored word (evidence for the adjudication queue)
        for i, box in enumerate(boxes):
            if not box["colors"]:
                continue
            tok = pairs[i]["token"]
            tag = (f"{tok['surah']}-{tok['ayah']}-{tok['position']}"
                   if tok else f"idx{i}")
            r = fitz.Rect(box["x0"] - 6, box["y0"] - 4,
                          box["x1"] + 6, box["y1"] + 4)
            page.get_pixmap(dpi=300, clip=r).save(
                OUT / "crops" / f"{mushaf_page}-{tag}.png")

        runtime = time.time() - t0
        results[mushaf_page] = dict(
            expected_tokens=len(expected), pdf_boxes=len(boxes),
            alignment="PASS" if aligned else "FAIL",
            colored_words=[
                dict(word=f"{p['token']['surah']}:{p['token']['ayah']}:"
                          f"{p['token']['position']}" if p["token"] else "?",
                     text=p["token"]["text"] if p["token"] else "?",
                     char_type=p["token"]["char_type"] if p["token"] else "?",
                     pdf_line=p["box"]["pdf_line"], colors=p["box"]["colors"])
                for p in pairs if p["box"]["colors"]],
            unknown_colors=sorted({c for b in boxes for c in b["colors"]
                                   if c.startswith("UNKNOWN")}),
            merge_log=merge_log,
            runtime_sec=round(runtime, 2))
        (OUT / f"extract-{mushaf_page}.json").write_text(
            json.dumps(dict(results[mushaf_page], pairs=pairs),
                       ensure_ascii=False, indent=1))
        print(f"page {mushaf_page}: expected={len(expected)} boxes={len(boxes)} "
              f"{'PASS' if aligned else 'FAIL'} "
              f"colored={len(results[mushaf_page]['colored_words'])} "
              f"unknown={results[mushaf_page]['unknown_colors']} "
              f"({runtime:.2f}s)")

    (OUT / "extract-summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1))
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
