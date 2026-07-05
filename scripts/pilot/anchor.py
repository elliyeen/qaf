#!/usr/bin/env python3
"""Automated token anchoring for the full 604-page run (backlog item 2).

Replaces the pilot's manually pinned ROW_TOKENS/FORCED_MERGES with
medallion-anchored segment alignment:

  * Every ayah-end medallion is one glyph pair (HQPB2 U+00A7 + U+00A8) —
    proven document-wide: exactly 6,236 across the PDF, >=1 per page.
  * The expected token stream has 'end' tokens at known indices, so boxes
    and tokens are aligned per inter-medallion SEGMENT (avg ~12 words).
    Residual merges/splits are resolved inside a segment with gap ranking,
    a width-model tie-break, and an ambiguity queue — a wrong resolution
    can no longer shift labels past a medallion.
  * Furniture rows (surah title / ayah-count / basmalah calligraphy) are
    dropped by hard signals: any Hamd2 glyph (basmalah), TNR parentheses
    (count row), >=3 MSH-Quraan1 glyphs (title ornaments), plus the
    residual backstop: a medallion-free row whose removal zeroes a large
    segment residual is furniture (logged, flagged for the visual audit).

All resolutions and margins are logged; anything ambiguous lands in the
returned `flags` list instead of being silently guessed.
"""
import json
import unicodedata
from pathlib import Path

_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / \
    "reports/pilot/width-model.json"
_WIDTH_MODEL = json.loads(_MODEL_PATH.read_text()) if _MODEL_PATH.exists() else {}

MEDALLION = ("HQPB2", 0xA7)
BASMALAH_FONT = "Hamd2"
# ornamental fonts used for the surah-title frame; islamweb's decorated
# juz/hizb-start pages (e.g. p50) use DecoType-ProfessionalNas instead of
# the plain-page MSH-Quraan1 ornament.
TITLE_FONTS = {"MSH-Quraan1", "DecoType-ProfessionalNas"}
STRIP = set("ۖۗۘۙۚۛ۝۞۩ۜ ـ")
# gap margins closer than this trigger the width-model tie-break
TIE_EPS = 0.15


def units(text, char_type):
    """expected ink width of a token, in letter units (fallback model)"""
    if char_type == "end":
        return 2.2
    return sum(1 for c in text if c not in STRIP
               and not unicodedata.combining(c)) or 1


MEDALLION_WIDTH = 16.5  # calibrated mean, reports/pilot/width-model.json note


def predicted_width(text, char_type):
    """Per-letter regression width (pt), calibrated from 251 verified pilot
    words (mean |err| 2.8pt, see scripts/pilot/anchor.py header). Falls back
    to the letter-count heuristic if no model file is present."""
    if char_type == "end":
        return MEDALLION_WIDTH
    if not _WIDTH_MODEL:
        return units(text, char_type) * 4.0
    total = 0.0
    for c in text:
        if c in STRIP or unicodedata.combining(c):
            continue
        total += _WIDTH_MODEL.get(c, _WIDTH_MODEL.get("__unknown__", 4.0))
    return total or 4.0


def span(wd):
    return min(g["x0"] for g in wd), max(g["x1"] for g in wd)


def is_furniture(row_glyphs, body_center=306.0, body_width=452.0):
    fonts = [g.get("font", "") for g in row_glyphs]
    n = len(row_glyphs)
    has_medallion = any(
        f == MEDALLION[0] and ord(g["c"]) == MEDALLION[1]
        for f, g in zip(fonts, row_glyphs))
    # basmalah calligraphy: a SHORT row dominated by the Hamd2 font
    # (body rows can contain a stray Hamd2 symbol glyph — 562 row 4)
    n_hamd = sum(1 for f in fonts if f == BASMALAH_FONT)
    if n_hamd >= 3 and n_hamd * 2 >= n:
        return "basmalah row"
    # ayah-count row: TimesNewRoman parentheses around the count
    if n < 40 and any(f == "TimesNewRomanPSMT" and g["c"] in "()"
                      for f, g in zip(fonts, row_glyphs)):
        return "ayah-count row"
    # surah-title row: narrow, centered, medallion-free, carrying the
    # MSH-Quraan1 ornament pair (short titles may fold the ayah-count
    # parenthetical into the same row, raising glyph count — so gate on
    # the ornament + geometry, not a glyph-count cap). A narrow BODY line
    # (page's last, mid-ayah) is right-aligned, so centering excludes it;
    # a narrow closing line of a surah carries its medallion.
    if not has_medallion and is_title_shaped(row_glyphs, body_center, body_width):
        return "title row"
    return None


def is_title_shaped(row_glyphs, body_center=306.0, body_width=452.0):
    """Centered + narrow, the geometric signature of title/count rows —
    shared by is_furniture's title check and the furniture backstop, so
    the backstop can't zap a real (but short, right-aligned) trailing
    content line the primary detector correctly leaves alone."""
    fonts = [g.get("font", "") for g in row_glyphs]
    x0 = min(g["x0"] for g in row_glyphs)
    x1 = max(g["x1"] for g in row_glyphs)
    centered = abs((x0 + x1) / 2 - body_center) < 40
    narrow = (x1 - x0) < 0.55 * body_width
    has_ornament = sum(1 for f in fonts if f in TITLE_FONTS) >= 2
    return centered and narrow and (has_ornament or len(row_glyphs) <= 25)


def is_end_box(wd):
    return any(g.get("font") == MEDALLION[0] and ord(g["c"]) == MEDALLION[1]
               for g in wd)


def width_cost(boxes, toks):
    """Fit between box widths (pt) and the per-letter regression model's
    predicted widths, with one segment-local affine correction (offset +
    scale) fit by least squares — absorbs font-size/kerning drift between
    pages while keeping the per-letter SHAPE, which is what discriminates
    ties the pure letter-count heuristic can't (e.g. مَعَاشًا vs a run of
    thin-lettered function words at the same count)."""
    widths = [span(w)[1] - span(w)[0] for _, w in boxes]
    preds = [predicted_width(t[4], t[3]) for t in toks]
    if len(widths) != len(preds) or not preds:
        return float("inf")
    n = len(preds)
    mp, mw = sum(preds) / n, sum(widths) / n
    varp = sum((p - mp) ** 2 for p in preds)
    scale = sum((p - mp) * (w - mw) for p, w in zip(preds, widths)) / varp \
        if varp > 1e-9 else 1.0
    offset = mw - scale * mp
    return sum(abs(w - (scale * p + offset))
               for w, p in zip(widths, preds)) / n


def resolve_segment(boxes, toks, seg_id, flags):
    """Make len(boxes) == len(toks) by merging/splitting inside the segment.
    boxes: [[row, glyphs]] mutable; returns resolved list. Merges only join
    boxes on the same row (a word never wraps); splits cut one box's glyph
    run at its largest internal gap."""
    delta = len(boxes) - len(toks)
    log = {"segment": seg_id, "delta": delta}
    if delta == 0:
        return boxes, log

    # furniture backstop: a title/count row whose unusual font(s) the hard
    # signals in is_furniture missed. Only fires on rows that are actually
    # title/count-SHAPED (centered + narrow, or dense in Hamd2) — never on
    # a legitimate short trailing content line (which is narrow but NOT
    # centered, since it's the tail of RTL text run off the row).
    if delta >= 3:
        from collections import Counter
        per_row = Counter(ri for ri, _ in boxes)
        cand_rows = [r for r, n in per_row.items() if n == delta]
        shaped = []
        for r in cand_rows:
            glyphs = [g for ri, wd in boxes if ri == r for g in wd]
            if is_title_shaped(glyphs) or \
                    sum(1 for g in glyphs if g.get("font") == BASMALAH_FONT) \
                    * 2 >= len(glyphs):
                shaped.append(r)
        if shaped:
            def row_extent(r):
                xs = [span(wd) for ri, wd in boxes if ri == r]
                return max(x1 for _, x1 in xs) - min(x0 for x0, _ in xs)
            drop = min(shaped, key=row_extent)
            flags.append({**log, "flag":
                          f"furniture backstop: dropped row {drop} "
                          f"({delta} boxes) — verify in visual audit"})
            boxes = [b for b in boxes if b[0] != drop]
            log.update(furniture_backstop_row=drop, delta_after=0)
            return boxes, log

    if delta > 0:      # too many boxes -> DP-assign box RUNS to tokens
        return dp_merge(boxes, toks, log, flags)

    # too few boxes -> split at internal glyph gaps
    from itertools import combinations
    cands = []
    for bi, (ri, wd) in enumerate(boxes):
        gs = sorted(wd, key=lambda g: -g["x1"])
        run_x0 = gs[0]["x0"]
        for i in range(1, len(gs)):
            cands.append((run_x0 - gs[i]["x1"], bi, i))
            run_x0 = min(run_x0, gs[i]["x0"])
    cands.sort(key=lambda c: -c[0])
    need = -delta
    if len(cands) < need:
        flags.append({**log, "flag": "not enough split candidates"})
        return None, log
    margin = (cands[need - 1][0] - cands[need][0]) \
        if len(cands) > need else None
    log.update(action="split", margin=None if margin is None
               else round(margin, 3))
    if margin is None or margin >= TIE_EPS:
        return apply_splits(boxes, cands[:need]), log
    pool = [c for c in cands if c[0] >= cands[need - 1][0] - 0.5]
    if len(pool) > 18:
        flags.append({**log, "flag": "split pool too large"})
        return apply_splits(boxes, cands[:need]), log
    scored = sorted(
        (width_cost(apply_splits(boxes, list(combo)), toks), list(combo))
        for combo in combinations(pool, need))
    best = scored[0]
    second = scored[1] if len(scored) > 1 else None
    log.update(width_fit={"best": round(best[0], 3),
                          "second": None if second is None
                          else round(second[0], 3)})
    if second is not None and second[0] < best[0] * 1.03:
        flags.append({**log, "flag": "split tie unresolved by width model"})
    return apply_splits(boxes, best[1]), log


def dp_merge(boxes, toks, log, flags):
    """Assign each token a contiguous run of boxes (never crossing a row
    boundary — a QAC word never wraps lines) minimizing total width-fit
    cost against the per-letter regression model. Exact DP, not a gap-rank
    heuristic: gap size alone is unreliable in justified text, where a real
    word boundary can have a SMALLER gap than a false one elsewhere in the
    same segment (pilot finding on 562, ayah 67:3 فَٱرْجِعِ boundary)."""
    n, m = len(boxes), len(toks)
    preds = [predicted_width(t[4], t[3]) for t in toks]
    same_row = [boxes[i][0] == boxes[i - 1][0] for i in range(1, n)]

    INF = float("inf")
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    par = [[-1] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(1, n + 1):
        # k = start index of the run ending at i (boxes[k:i] -> token j-1)
        k = i - 1
        run_w = span(boxes[i - 1][1])[1] - span(boxes[i - 1][1])[0]
        while True:
            for j in range(1, m + 1):
                if dp[k][j - 1] == INF:
                    continue
                cost = dp[k][j - 1] + abs(run_w - preds[j - 1])
                if cost < dp[i][j]:
                    dp[i][j] = cost
                    par[i][j] = k
            if k == 0 or not same_row[k - 1]:
                break
            k -= 1
            run_w = span(boxes[k][1])[1] - span(boxes[i - 1][1])[0]

    if dp[n][m] == INF:
        flags.append({**log, "flag": "DP found no valid assignment"})
        return None, log

    bounds, i, j = [], n, m
    while j > 0:
        k = par[i][j]
        bounds.append((k, i))
        i, j = k, j - 1
    bounds.reverse()
    log.update(action="dp_merge", cost=round(dp[n][m] / m, 3))
    out = [[boxes[k][0], [g for _, wd in boxes[k:i] for g in wd]]
           for k, i in bounds]
    return out, log


def apply_merges(boxes, indices):
    out = [[ri, list(wd)] for ri, wd in boxes]
    for i in sorted(indices, reverse=True):
        out[i - 1][1].extend(out[i][1])
        del out[i]
    return out


def apply_splits(boxes, chosen):
    by_box = {}
    for _, bi, i in chosen:
        by_box.setdefault(bi, set()).add(i)
    out = []
    for bi, (ri, wd) in enumerate(boxes):
        if bi not in by_box:
            out.append([ri, wd])
            continue
        gs = sorted(wd, key=lambda g: -g["x1"])
        cur = []
        for i, g in enumerate(gs):
            if i in by_box[bi] and cur:
                out.append([ri, cur])
                cur = []
            cur.append(g)
        if cur:
            out.append([ri, cur])
    return out


def align(rows_boxes, expected, page_no):
    """rows_boxes: [(row_idx, glyphs)] reading order, furniture already
    dropped. expected: word_layout rows (surah, ayah, position, char_type,
    text). Returns (flat_boxes, logs, flags) — flat_boxes is None if the
    page cannot be aligned (queued for manual review)."""
    flags, logs = [], []
    b_end = [i for i, (_, wd) in enumerate(rows_boxes) if is_end_box(wd)]
    t_end = [i for i, t in enumerate(expected) if t[3] == "end"]
    if len(b_end) != len(t_end):
        flags.append({"page": page_no, "flag":
                      f"medallion count {len(b_end)} != end tokens {len(t_end)}"})
        return None, logs, flags

    out, pb, pt = [], 0, 0
    anchors = list(zip(b_end, t_end)) + [(len(rows_boxes), len(expected))]
    for k, (bi, ti) in enumerate(anchors):
        seg_boxes = [list(b) for b in rows_boxes[pb:bi]]
        seg_toks = expected[pt:ti]
        resolved, log = resolve_segment(seg_boxes, seg_toks,
                                        f"p{page_no}s{k}", flags)
        logs.append(log)
        if resolved is None:
            return None, logs, flags
        out.extend(resolved)
        if bi < len(rows_boxes):            # the medallion box itself
            out.append(list(rows_boxes[bi]))
        pb, pt = bi + 1, ti + 1
    return out, logs, flags
