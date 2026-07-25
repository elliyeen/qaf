#!/usr/bin/env python3
"""Phase 0 division cross-verification: Tanzil quran-data.xml (ref #1)
vs quran.com v4 verse fields (ref #2). Any disagreement is a phase-halting
conflict. Also verifies per-surah ayah counts against both references.

Exit 0 = the two independent references agree everywhere.
"""
import json, sys, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tree = ET.parse(ROOT / "data/reference/tanzil-quran-data.xml")
root = tree.getroot()
verses = json.load(open(ROOT / "data/reference/qurancom-verses.json"))
by_key = {v["key"]: v for v in verses}
conflicts = []

# --- per-surah ayah counts ---
tanzil_counts = {}
for s in root.find("suras"):
    tanzil_counts[int(s.get("index"))] = int(s.get("ayas"))
qc_counts = {}
for v in verses:
    s = int(v["key"].split(":")[0])
    qc_counts[s] = qc_counts.get(s, 0) + 1
for s in range(1, 115):
    if tanzil_counts[s] != qc_counts.get(s):
        conflicts.append(f"surah {s}: tanzil {tanzil_counts[s]} ayahs vs quran.com {qc_counts.get(s)}")
total = sum(tanzil_counts.values())
if total != 6236:
    conflicts.append(f"tanzil total {total} != 6236")

# --- page starts (604) ---
page_checked = 0
for p in root.find("pages"):
    idx, sura, aya = int(p.get("index")), int(p.get("sura")), int(p.get("aya"))
    key = f"{sura}:{aya}"
    v = by_key.get(key)
    if v is None:
        conflicts.append(f"page {idx}: tanzil start {key} not in quran.com data")
    elif v["page"] != idx:
        conflicts.append(f"page {idx}: tanzil starts at {key}, quran.com puts {key} on page {v['page']}")
    page_checked += 1
if page_checked != 604:
    conflicts.append(f"tanzil lists {page_checked} pages, expected 604")

# --- juz starts (30) ---
juz_checked = 0
for j in root.find("juzs"):
    idx, sura, aya = int(j.get("index")), int(j.get("sura")), int(j.get("aya"))
    v = by_key.get(f"{sura}:{aya}")
    if v is None or v["juz"] != idx:
        conflicts.append(f"juz {idx}: tanzil start {sura}:{aya} vs quran.com juz {v['juz'] if v else '??'}")
    juz_checked += 1
if juz_checked != 30:
    conflicts.append(f"tanzil lists {juz_checked} juzs, expected 30")

# --- rub quarters (240) — tanzil <hizbs> are quarter-hizb marks ---
rub_checked = 0
for h in root.find("hizbs"):
    idx, sura, aya = int(h.get("index")), int(h.get("sura")), int(h.get("aya"))
    v = by_key.get(f"{sura}:{aya}")
    if v is None or v["rub"] != idx:
        conflicts.append(f"rub {idx}: tanzil start {sura}:{aya} vs quran.com rub {v['rub'] if v else '??'}")
    rub_checked += 1
if rub_checked != 240:
    conflicts.append(f"tanzil lists {rub_checked} rub marks, expected 240")

# --- monotonicity of quran.com fields in mushaf order ---
prev = (0, 0, 0, 0)
for v in verses:
    cur = (v["page"], v["juz"], v["hizb"], v["rub"])
    for name, a, b in zip(("page", "juz", "hizb", "rub"), prev, cur):
        if b < a:
            conflicts.append(f"{v['key']}: {name} decreases ({a} -> {b})")
    prev = cur

print(f"checked: 114 surah counts, {page_checked} pages, {juz_checked} juzs, {rub_checked} rubs")
if conflicts:
    print(f"CONFLICTS ({len(conflicts)}):")
    for c in conflicts[:50]:
        print("  -", c)
    sys.exit(1)
print("PASS — both references agree on all division boundaries")
