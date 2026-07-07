#!/usr/bin/env python3
"""Phase 0 loader: populate pages, ayahs.page_id/juz_id/hizb/rub, word_layout.

Prerequisite: scripts/verify_divisions.py must PASS (two-reference agreement).
Idempotent: wipes and reloads the division data it owns.
"""
import json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
verses = json.load(open(ROOT / "data/reference/qurancom-verses.json"))
pages_json = json.load(open(ROOT / "data/reference/qurancom-page-lines.json"))
db = sqlite3.connect(ROOT / "qaf.db")

# pages: id 1..604, juz_id = juz of first verse on the page
page_juz = {}
for v in verses:
    page_juz.setdefault(v["page"], v["juz"])
assert len(page_juz) == 604, f"expected 604 pages, got {len(page_juz)}"

db.execute("DELETE FROM pages")
db.executemany("INSERT INTO pages (id, juz_id) VALUES (?, ?)",
               sorted(page_juz.items()))

# ayahs: page_id, juz_id, hizb, rub
n = 0
for v in verses:
    s, a = map(int, v["key"].split(":"))
    cur = db.execute(
        """UPDATE ayahs SET page_id=?, juz_id=?, hizb=?, rub=?
           WHERE surah_id=? AND ayah_number=?""",
        (v["page"], v["juz"], v["hizb"], v["rub"], s, a))
    n += cur.rowcount
assert n == 6236, f"updated {n} ayahs, expected 6236"

# word_layout
db.execute("DELETE FROM word_layout")
rows = []
for page, words in pages_json.items():
    for w in words:
        s, a, pos = map(int, w["key"].split(":"))
        rows.append((int(page), w["line"], s, a, pos, w["type"]))
db.executemany(
    "INSERT INTO word_layout (page, line, surah, ayah, position, char_type) "
    "VALUES (?, ?, ?, ?, ?, ?)", rows)
db.commit()

wl = db.execute("SELECT COUNT(*), SUM(char_type='word'), SUM(char_type='end') FROM word_layout").fetchone()
print(f"pages: 604 | ayahs updated: {n} | word_layout: {wl[0]} ({wl[1]} words + {wl[2]} end markers)")

# alignment check: QPC word count per ayah vs QAC words table
mismatches = db.execute("""
    SELECT w.surah, w.ayah, w.qac, l.qpc FROM
      (SELECT surah, ayah, COUNT(*) qac FROM words GROUP BY surah, ayah) w
    JOIN
      (SELECT surah, ayah, COUNT(*) qpc FROM word_layout WHERE char_type='word'
       GROUP BY surah, ayah) l
      ON w.surah=l.surah AND w.ayah=l.ayah
    WHERE w.qac != l.qpc
""").fetchall()
print(f"QAC-vs-QPC per-ayah word-count mismatches: {len(mismatches)}")
for m in mismatches[:15]:
    print("  ", m)
sys.exit(0)
