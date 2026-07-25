#!/usr/bin/env python3
"""TEST_CASE.md pilot stage 2: align observed colored blobs (blobs.json)
against the expected colored-word sequence from our derived layer, bucket
every disagreement, and emit the pilot report data + adjudication crops.

Expected classes come from:
  - word_tajweed recitation 2: sakt/imalah/ishmam + idgham_* (mapped to the
    PDF legend's five classes; ikhfa/iqlab/madd etc. are NOT in the legend)
  - khalaf_deltas kind in (vocalization, rasm): the purple
    'word differing from Hafs' class

Observed sequence = blobs in reading order. Alignment = per-page sequence
alignment on class symbols (Needleman-Wunsch, match=same class).
Buckets: match | unpredicted (PDF colored, we didn't) | unobserved (we
predicted, PDF didn't). Every non-match gets a crop for the adjudication
queue.
"""
import json, sqlite3, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "reports/pilot"

# the PDF's own ayah range per page (its line flow differs from QPC — R5)
PAGE_RANGES = {1: (1, 1, 7), 562: (67, 1, 10), 582: (78, 1, 30)}
PAGE_FILES = {1: "page-1-001.png", 562: "page-562-562.png", 582: "page-582-582.png"}

CLASS_OF_RULE = {
    "sakt": "sakt", "imalah": "imalah", "ishmam": "ishmam",
    "idgham_ghunnah": "idgham", "idgham_bila_ghunnah": "idgham",
    "idgham_shafawi": "idgham",
}

db = sqlite3.connect(ROOT / "qaf.db")
blobs = json.loads((PILOT / "blobs.json").read_text())

def expected_sites(surah, a0, a1):
    """[(ayah, position, word, class)] in mushaf order."""
    sites = {}
    for ayah, pos, rule in db.execute(
            "SELECT ayah, position, rule FROM word_tajweed "
            "WHERE recitation_id=2 AND surah=? AND ayah BETWEEN ? AND ? "
            "ORDER BY ayah, position", (surah, a0, a1)):
        cls = CLASS_OF_RULE.get(rule)
        if cls:
            sites.setdefault((ayah, pos), set()).add(cls)
    for ayah, pos in db.execute(
            "SELECT ayah, position FROM khalaf_deltas WHERE surah=? AND "
            "ayah BETWEEN ? AND ? AND kind IN ('vocalization','rasm') "
            "AND position IS NOT NULL", (surah, a0, a1)):
        sites.setdefault((ayah, pos), set()).add("hafs_divergent")
    out = []
    for (ayah, pos), classes in sorted(sites.items()):
        w = db.execute("SELECT arabic FROM words WHERE surah=? AND ayah=? AND position=?",
                       (surah, ayah, pos)).fetchone()
        for cls in sorted(classes):
            out.append({"ayah": ayah, "position": pos,
                        "word": w[0] if w else "?", "class": cls})
    return out

def align(exp, obs):
    """Needleman-Wunsch over class sequences. Returns list of
    (kind, exp_item|None, obs_item|None)."""
    n, m = len(exp), len(obs)
    GAP = -2
    score = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): score[i][0] = i * GAP
    for j in range(1, m + 1): score[0][j] = j * GAP
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = 3 if exp[i-1]["class"] == obs[j-1]["class"] else -3
            score[i][j] = max(score[i-1][j-1] + s,
                              score[i-1][j] + GAP, score[i][j-1] + GAP)
    pairs, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and score[i][j] == score[i-1][j-1] + \
                (3 if exp[i-1]["class"] == obs[j-1]["class"] else -3):
            kind = "match" if exp[i-1]["class"] == obs[j-1]["class"] else "class_mismatch"
            pairs.append((kind, exp[i-1], obs[j-1])); i, j = i-1, j-1
        elif i > 0 and score[i][j] == score[i-1][j] + GAP:
            pairs.append(("unobserved", exp[i-1], None)); i -= 1
        else:
            pairs.append(("unpredicted", None, obs[j-1])); j -= 1
    return pairs[::-1]

report, adj_id = {}, 0
crops_dir = PILOT / "crops"; crops_dir.mkdir(exist_ok=True)

for page_no, (surah, a0, a1) in PAGE_RANGES.items():
    exp = expected_sites(surah, a0, a1)
    obs = blobs[str(page_no)]["blobs"]
    # consecutive same-class observed blobs may be one multi-word site
    # (sakt pairs color both words); keep as-is, alignment gaps show it.
    pairs = align(exp, obs)
    img = Image.open(PILOT / PAGE_FILES[page_no])
    rows, counts = [], {"match": 0, "class_mismatch": 0,
                        "unpredicted": 0, "unobserved": 0}
    for kind, e, o in pairs:
        counts[kind] += 1
        row = {"kind": kind,
               "expected": (f'{surah}:{e["ayah"]} w{e["position"]} '
                            f'{e["word"]} [{e["class"]}]') if e else None,
               "observed": (f'[{o["class"]}] ΔE={o["delta_e"]}') if o else None}
        if kind != "match" and o:
            adj_id += 1
            crop = img.crop((max(o["x0"]-90, 0), max(o["y0"]-40, 0),
                             o["x1"]+90, o["y1"]+40))
            crop.save(crops_dir / f"adj-{page_no}-{adj_id:02d}.png")
            row["crop"] = f"crops/adj-{page_no}-{adj_id:02d}.png"
            row["box"] = [o["x0"], o["y0"], o["x1"], o["y1"]]
        rows.append(row)
    report[page_no] = {
        "expected_sites": len(exp), "observed_blobs": len(obs),
        "counts": counts, "rows": rows,
        "agreement_pct": round(100 * counts["match"] /
                               max(len(exp), len(obs)), 1) if (exp or obs) else 100.0,
    }
    print(f"page {page_no}: expected {len(exp)} observed {len(obs)} -> {counts}")

(PILOT / "diff.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
print("wrote reports/pilot/diff.json + crops/")
