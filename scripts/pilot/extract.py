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

Word segmentation and page-furniture removal (title/ayah-count/basmalah
rows) are fully automated in anchor.py: is_furniture() drops title/count/
basmalah rows by font+geometry signature, then anchor.align() uses the
6,236 ayah-end medallions (unmistakable HQPB2 glyph pair, exact count
proven page-by-page) as hard anchors, resolving any residual box-count
mismatch inside each inter-medallion segment with an exact DP fit against
a per-letter width-regression model (calibrated from this file's own
pilot-verified output — see reports/pilot/width-model.json). No manual
per-page pins. Token count must equal word_layout's count for the page
EXACTLY, or the page fails alignment (Table 1 gate).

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

import anchor

import fitz

ROOT = Path(__file__).resolve().parent.parent.parent
PDF = ROOT / "data/reference/khalaf-an-hamzah.pdf"
DB = f"file:{ROOT}/qaf.db?mode=ro"
OUT = ROOT / "reports/pilot"

PAGE_MAP_PATH = ROOT / "data/reference/khalaf-page-map.json"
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

# R5: the islamweb edition re-flows text within surahs, so PDF page N does
# not always hold QPC page N's ayah range (it re-syncs at surah/juz
# boundaries). scripts/build_page_map.py (6/6 gates PASS, see
# reports/page-map/RESULTS.md) computed the true per-PDF-page ayah range
# for all 604 pages via medallion counting — load it instead of hand-pinning.
def load_page_map():
    m = json.loads(PAGE_MAP_PATH.read_text())
    assert all(m["meta"]["gates"].values()), "page map gates not all PASS"
    return {p["page"]: p for p in m["pages"]}


PAGE_MAP = load_page_map()
PAGES = sorted(PAGE_MAP)  # default: full 604-page run; override via CLI args
if len(sys.argv) > 1:
    PAGES = [int(a) for a in sys.argv[1:]]
PDF_CONTENT = {p: (tuple(e["start"]), tuple(e["end"]))
              for p, e in PAGE_MAP.items()}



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
                                       c=ch["c"], color=s["color"],
                                       font=s["font"]))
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


def raw_boxes(rows):
    """Steps 1-3 of segmentation (fragment/space split, containment merge,
    zero-width mark attachment) for ALL rows, with furniture rows dropped
    via anchor.is_furniture. Returns ([(row_idx, glyphs)], dropped_log)."""
    span = lambda wd: (min(g["x0"] for g in wd), max(g["x1"] for g in wd))
    out, dropped = [], []
    ri = 0
    for row in rows:
        row_glyphs = [g for f in row for g in f if g["c"] != " "]
        if not row_glyphs:
            continue
        why = anchor.is_furniture(row_glyphs)
        if why:
            dropped.append(dict(reason=why, n_glyphs=len(row_glyphs)))
            continue
        # TimesNewRomanPSMT never appears in Quranic word text document-wide
        # (surveyed all 604 pages: body-region uses of this font are only
        # the ayah-count "(N)" parenthetical — already dropped whole-row
        # above — plus exactly one stray artifact period, p531). Any
        # instance reaching here is page-furniture noise, not word content.
        row = [[g for g in f if g.get("font") != "TimesNewRomanPSMT"]
              for f in row]
        row = [f for f in row if f]
        if not row:
            dropped.append(dict(reason="stray non-Quranic glyph",
                               n_glyphs=len(row_glyphs)))
            continue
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
        for wd in words:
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
        for wd in merged:
            x0, x1 = span(wd)
            if x1 - x0 < 1.0 and attached:
                attached[-1].extend(wd)
            else:
                attached.append(wd)
        out.extend((ri, wd) for wd in attached)
        ri += 1
    return out, dropped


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
            flags = PAGE_MAP.get(mushaf_page, {}).get("flags", [])
            if "end_medallion_on_next_page" in flags:
                # this page's last ayah's end-medallion prints at the TOP of
                # the next page (khalaf-page-map.json note) — drop it here
                assert expected and expected[-1][3] == "end"
                expected = expected[:-1]
            if "leading_medallion_of_previous_ayah" in flags:
                # the end-medallion belonging to the PREVIOUS page's last
                # ayah renders at the top of this page — prepend it
                prev_end = db.execute(
                    "SELECT surah, ayah, position, char_type, text "
                    "FROM word_layout WHERE surah=? AND ayah=? "
                    "AND char_type='end'", (s0, a0 - 1)).fetchall()
                assert len(prev_end) == 1
                expected = prev_end + expected
        else:
            expected = db.execute(
                "SELECT surah, ayah, position, char_type, text FROM word_layout "
                "WHERE page=? ORDER BY line, surah, ayah, position",
                (mushaf_page,)).fetchall()

        boxes, dropped = raw_boxes(page_rows(page))
        flat, seg_logs, flags = anchor.align(boxes, expected, mushaf_page)
        merge_log = dict(segments=[l for l in seg_logs if l.get("delta")],
                         furniture_dropped=dropped, flags=flags)
        aligned = flat is not None and len(flat) == len(expected) \
            and not merge_log["flags"]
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
