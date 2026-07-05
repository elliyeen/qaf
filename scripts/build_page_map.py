#!/usr/bin/env python3
"""R5 deliverable: the 604-page PDF -> ayah-range map (Khalaf page map).

The pilot proved (RESULTS.md, PDF_CONTENT pin) that the islamweb edition
re-flows text within surahs, so PDF page N does not always hold QPC page N's
ayah range. Page-true rendering follows the PDF (RISKS.md R5), which makes a
full per-page map a required Phase-1 input. This script builds it from the
PDF's vector layer without OCR:

  1. MEDALLION SIGNATURE. The ayah-end medallion is typeset as two half
     glyphs in font HQPB2: char 0xA7 (left half) + 0xA8 (right half),
     horizontally adjacent. Pinned by exact-count match on all three pilot
     pages (7 on p1 / 10 on p562 / 30 on p582) and by the whole-book total.
     Page furniture (surah frames MSH-Quraan1/Hamd2, footer legend
     DecoType, page numbers Times) never uses HQPB2, so the count cannot
     be inflated by non-body content.

  2. RUNNING WALK. Cumulative medallion count = global ayah index (Kufi
     order, 6,236). Page i's range is [c_{i-1}+1 .. c_i] converted to
     surah:ayah via the DB's per-surah ayah counts.

  3. SPLIT-MEDALLION ADJUSTMENT. Exactly one page break in the book falls
     between an ayah's last word and its medallion: 45:13's text ends
     p499 but its medallion prints at the top of p500 (verified visually;
     probe strips in reports/page-map/). Detected structurally, not
     hard-coded: a page whose lowest body row does not end in a medallion
     must be followed by a page whose first body row starts with one, and
     the walk shifts that ayah's TEXT back to the earlier page. The map
     records both pages' flags so the full-run aligner knows p499 has no
     'end' token for 45:13 and p500 has an extra one.

  4. QPC DIFF. Per-page ranges are compared against word_layout (QPC
     Madani layout). Mismatches are EXPECTED (bucket-b analog: same text,
     different pagination) and are emitted as the spot-check queue with a
     rendered bottom-of-page / top-of-next-page strip per boundary so a
     human can read the medallion numbers directly.

Gates (exit 1 if any fails):
  G1 PDF has 604 pages and its SHA-256 matches PROVENANCE.md.
  G2 left-half and right-half medallion counts agree on every page.
  G3 total medallions = 6,236 and no page has zero.
  G4 every trailing-medallion anomaly pairs with a leading-medallion page.
  G5 pinned landmarks: p1 = 1:1-7, p562 = 67:1-10 and p563 starts 67:11
     (the pilot's visually verified PDF_CONTENT pin), p582 = 78:1-30,
     p604 ends 114:6.
  G6 map covers all 6,236 ayahs exactly once (ranges chain with no gaps).

Outputs: data/reference/khalaf-page-map.json (the map),
reports/page-map/RESULTS.md (+ probe strips per QPC-mismatch boundary).
Read-only on qaf.db and the PDF.
"""
import hashlib
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data/reference/khalaf-an-hamzah.pdf"
DB = f"file:{ROOT}/qaf.db?mode=ro"
MAP_OUT = ROOT / "data/reference/khalaf-page-map.json"
REPORT_DIR = ROOT / "reports/page-map"

PDF_SHA256 = "a3f274188ea74f324f741584389460beed25996f0fdb091efad26fc73146d0a8"
N_PAGES = 604
N_AYAHS = 6236
HQPB = {"HQPB1", "HQPB2", "HQPB3", "HQPB4", "HQPB5"}
MEDALLION_FONT = "HQPB2"
MEDALLION_LEFT, MEDALLION_RIGHT = "\xa7", "\xa8"
ROW_TOL = 8  # pt window that captures one visual row's glyph tops

# pilot-verified landmarks (G5): visual evidence in reports/pilot/
PINNED = {
    1: ((1, 1), (1, 7)),
    562: ((67, 1), (67, 10)),   # probe-pdf561.png: ends at medallion 10
    582: ((78, 1), (78, 30)),
}
PINNED_STARTS = {563: (67, 11)}  # probe-pdf562.png
LAST_AYAH = (114, 6)


def body_glyphs(page):
    """All non-space glyphs set in the Quran body fonts, as
    (bbox, font, char) triples. Furniture fonts are excluded up front."""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["font"] not in HQPB:
                    continue
                for ch in s["chars"]:
                    if ch["c"] == " ":
                        continue
                    out.append((ch["bbox"], s["font"], ch["c"]))
    return out


def is_medallion(glyph):
    _, font, c = glyph
    return font == MEDALLION_FONT and c in (MEDALLION_LEFT, MEDALLION_RIGHT)


def page_features(page):
    """Medallion counts plus whether the page's body text ends/starts on a
    medallion (leftmost glyph of the lowest row / rightmost of the first)."""
    glyphs = body_glyphs(page)
    left = sum(1 for g in glyphs
               if g[1] == MEDALLION_FONT and g[2] == MEDALLION_LEFT)
    right = sum(1 for g in glyphs
                if g[1] == MEDALLION_FONT and g[2] == MEDALLION_RIGHT)
    y_hi = max(g[0][1] for g in glyphs)
    last_row = [g for g in glyphs if g[0][1] > y_hi - ROW_TOL]
    y_lo = min(g[0][1] for g in glyphs)
    first_row = [g for g in glyphs if g[0][1] < y_lo + ROW_TOL]
    return dict(
        left=left, right=right,
        ends_on_medallion=is_medallion(min(last_row, key=lambda g: g[0][0])),
        starts_on_medallion=is_medallion(max(first_row, key=lambda g: g[0][2])),
        y_first=y_lo, y_last=y_hi)


def load_reference(db):
    """(global-index converter, QPC per-page ranges from word_layout)."""
    cum = []
    g = 0
    for s, n in db.execute(
            "SELECT surah_id, COUNT(*) FROM ayahs "
            "GROUP BY surah_id ORDER BY surah_id"):
        cum.append((g, s))
        g += n
    total = g

    def to_sa(gidx):
        lo = max(i for i, (g0, _) in enumerate(cum) if gidx > g0)
        return (cum[lo][1], gidx - cum[lo][0])

    qpc = {}
    for p, s0, a0, s1, a1 in db.execute("""
        SELECT page,
          (SELECT surah FROM word_layout w WHERE w.page = x.page
             ORDER BY surah, ayah LIMIT 1),
          (SELECT ayah  FROM word_layout w WHERE w.page = x.page
             ORDER BY surah, ayah LIMIT 1),
          (SELECT surah FROM word_layout w WHERE w.page = x.page
             ORDER BY surah DESC, ayah DESC LIMIT 1),
          (SELECT ayah  FROM word_layout w WHERE w.page = x.page
             ORDER BY surah DESC, ayah DESC LIMIT 1)
        FROM (SELECT DISTINCT page FROM word_layout) x ORDER BY page"""):
        qpc[p] = ((s0, a0), (s1, a1))
    return total, to_sa, qpc


def probe_strip(doc, mushaf_page, feats, tag):
    """Render the last (or first) body rows of a page for the human
    spot-check queue: enough context to read the medallion numbers."""
    page = doc[mushaf_page - 1]
    if tag == "bottom":
        clip = fitz.Rect(60, feats["y_last"] - 42, 552, feats["y_last"] + 26)
    else:
        clip = fitz.Rect(60, feats["y_first"] - 12, 552, feats["y_first"] + 56)
    out = REPORT_DIR / f"probe-{mushaf_page}-{tag}.png"
    page.get_pixmap(dpi=150, clip=clip).save(out)
    return out.name


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    gates = {}

    sha = hashlib.sha256(PDF.read_bytes()).hexdigest()
    doc = fitz.open(PDF)
    gates["G1_pdf_identity"] = doc.page_count == N_PAGES and sha == PDF_SHA256

    feats = [page_features(doc[i]) for i in range(doc.page_count)]
    gates["G2_half_glyphs_agree"] = all(f["left"] == f["right"] for f in feats)
    counts = [f["left"] for f in feats]
    gates["G3_total_and_nonzero"] = (
        sum(counts) == N_AYAHS and all(c > 0 for c in counts))

    # split-medallion pages: text ends on page i, medallion prints on i+1
    trailing = [i + 1 for i, f in enumerate(feats)
                if not f["ends_on_medallion"] and i + 1 < N_PAGES]
    leading = [i + 1 for i, f in enumerate(feats) if f["starts_on_medallion"]]
    gates["G4_split_medallions_pair"] = leading == [p + 1 for p in trailing]

    db = sqlite3.connect(DB, uri=True)
    total, to_sa, qpc = load_reference(db)
    assert total == N_AYAHS

    split_end = set(trailing)          # ayah text ends here, medallion next page
    split_start = {p + 1 for p in trailing}
    pages, c = [], 0
    for i, m in enumerate(counts):
        p = i + 1
        start_g, c = c + 1, c + m
        end_g = c
        flags = []
        if p in split_end:
            end_g += 1               # the in-progress ayah's text IS on this page
            flags.append("end_medallion_on_next_page")
        if p in split_start:
            start_g += 1             # first medallion closes the previous page's ayah
            flags.append("leading_medallion_of_previous_ayah")
        start, end = to_sa(start_g), to_sa(end_g)
        pages.append(dict(
            page=p, start=list(start), end=list(end), medallions=m,
            matches_qpc=qpc[p] == (start, end), flags=flags,
            _start_g=start_g, _end_g=end_g))

    gates["G5_pinned_landmarks"] = (
        all((tuple(pages[p - 1]["start"]), tuple(pages[p - 1]["end"])) == v
            for p, v in PINNED.items())
        and all(tuple(pages[p - 1]["start"]) == v
                for p, v in PINNED_STARTS.items())
        and tuple(pages[-1]["end"]) == LAST_AYAH)

    # ranges must chain over all 6,236 ayahs: page i+1 picks up exactly where
    # page i left off (in global ayah-index terms), start at 1, end at 6236
    chain_ok = pages[0]["_start_g"] == 1 and pages[-1]["_end_g"] == N_AYAHS
    for a, b in zip(pages, pages[1:]):
        chain_ok &= b["_start_g"] == a["_end_g"] + 1
    gates["G6_full_coverage"] = chain_ok
    for pg in pages:
        del pg["_start_g"], pg["_end_g"]

    mismatches = [pg for pg in pages if not pg["matches_qpc"]]
    for pg in mismatches:
        p = pg["page"]
        pg["probes"] = [probe_strip(doc, p, feats[p - 1], "bottom")]
        if p + 1 <= N_PAGES:
            pg["probes"].append(probe_strip(doc, p + 1, feats[p], "top"))

    ok = all(gates.values())
    MAP_OUT.write_text(json.dumps(dict(
        meta=dict(
            source_pdf=PDF.name, sha256=sha, generated=str(date.today()),
            generator="scripts/build_page_map.py",
            method="HQPB2 0xA7/0xA8 medallion count, running Kufi walk",
            gates=gates,
            notes=[
                "start/end are inclusive [surah, ayah] of ayah TEXT on the page.",
                "end_medallion_on_next_page: last ayah's end-token prints on "
                "the next page — word_layout alignment must drop that 'end' "
                "row here and add it to the next page.",
                "matches_qpc compares against word_layout's Madani ranges; "
                "false = re-flowed page (R5), see reports/page-map/RESULTS.md.",
            ]),
        pages=pages), ensure_ascii=False, indent=1))

    lines = [
        "# PDF -> Ayah-Range Map — RESULTS",
        "",
        f"**Generated:** {date.today()} by `scripts/build_page_map.py` · "
        f"map: `data/reference/khalaf-page-map.json`",
        "",
        "## Gates",
        "",
    ]
    lines += [f"- {'PASS' if v else '**FAIL**'} — {k}" for k, v in gates.items()]
    lines += [
        "",
        f"## QPC mismatches — {len(mismatches)} pages (spot-check queue)",
        "",
        "Expected under R5 (edition re-flows within surahs; same text, "
        "different page breaks). Verify each boundary by reading the "
        "medallion numbers in the probe strips.",
        "",
        "| PDF page | PDF range | QPC range | evidence |",
        "|---|---|---|---|",
    ]
    for pg in mismatches:
        (s0, a0), (s1, a1) = pg["start"], pg["end"]
        (q0, q1) = qpc[pg["page"]]
        lines.append(
            f"| {pg['page']} | {s0}:{a0}–{s1}:{a1} "
            f"| {q0[0]}:{q0[1]}–{q1[0]}:{q1[1]} "
            f"| {', '.join(pg.get('probes', []))} |")
    split_pages = [pg for pg in pages if pg["flags"]]
    lines += ["", "## Split-medallion pages", ""]
    for pg in split_pages:
        lines.append(f"- p{pg['page']}: {pg['flags']} "
                     f"(range {pg['start']}–{pg['end']})")
    lines += [
        "",
        "## Sign-off",
        "",
        "- [ ] Boundary strips reviewed — map approved for the full "
        "604-page verify run.",
        "",
    ]
    (REPORT_DIR / "RESULTS.md").write_text("\n".join(lines))

    print(f"gates: {gates}")
    print(f"medallions: {sum(counts)}  mismatch pages vs QPC: "
          f"{len(mismatches)}  split-medallion: {trailing}/{sorted(leading)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
