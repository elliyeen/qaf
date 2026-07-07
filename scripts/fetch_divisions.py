#!/usr/bin/env python3
"""Fetch per-ayah division data (page/juz/hizb/rub) + uthmani text from quran.com v4.

Output: data/reference/qurancom-verses.json
  [{ "key": "1:1", "page": 1, "juz": 1, "hizb": 1, "rub": 1, "text": "..." }, ...]

This is reference source #2 (Tanzil quran-data.xml is #1). Used by Phase 0
verification: any conflict between the two halts the phase.
"""
import json, sys, time, urllib.request

BASE = "https://api.quran.com/api/v4/verses/by_chapter/{c}?per_page=300&page={p}&fields=text_uthmani,page_number,juz_number,hizb_number,rub_el_hizb_number"
OUT = "data/reference/qurancom-verses.json"

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "qaf-phase0/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

verses = []
for c in range(1, 115):
    page = 1
    while True:
        data = get(BASE.format(c=c, p=page))
        for v in data["verses"]:
            verses.append({
                "key": v["verse_key"],
                "page": v["page_number"],
                "juz": v["juz_number"],
                "hizb": v["hizb_number"],
                "rub": v["rub_el_hizb_number"],
                "text": v["text_uthmani"],
            })
        if data["pagination"]["next_page"]:
            page = data["pagination"]["next_page"]
        else:
            break
    print(f"chapter {c}: total so far {len(verses)}", file=sys.stderr)

with open(OUT, "w") as f:
    json.dump(verses, f, ensure_ascii=False)
print(f"wrote {len(verses)} verses to {OUT}")
