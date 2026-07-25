#!/usr/bin/env python3
"""Fetch per-word page layout (line numbers) for all 604 Madani pages
from quran.com v4 (QPC V1 Madani layout).

Output: data/reference/qurancom-page-lines.json
  { "1": [ {"key":"1:1:1","line":2,"text":"بِسْمِ"}, ... ], ... }

Word keys are surah:ayah:position. 'line' is the line number on the
15-line Madani page. Ayah-end markers appear as word char_type 'end'.
"""
import json, sys, time, urllib.request

BASE = ("https://api.quran.com/api/v4/verses/by_page/{p}?per_page=300&words=true"
        "&word_fields=line_number,text_uthmani,char_type_name")
OUT = "data/reference/qurancom-page-lines.json"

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

pages = {}
for p in range(1, 605):
    data = get(BASE.format(p=p))
    words = []
    for v in data["verses"]:
        for w in v["words"]:
            words.append({
                "key": f'{v["verse_key"]}:{w["position"]}',
                "line": w["line_number"],
                "type": w["char_type_name"],
                "text": w.get("text_uthmani") or "",
            })
    pages[str(p)] = words
    if p % 50 == 0:
        print(f"page {p}", file=sys.stderr)

with open(OUT, "w") as f:
    json.dump(pages, f, ensure_ascii=False)
print(f"wrote {len(pages)} pages to {OUT}")
