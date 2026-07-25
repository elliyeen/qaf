#!/usr/bin/env python3
"""Phase 0 base-text audit: verify ayahs.text_uthmani against the declared
source (Quranic Arabic Corpus v0.4 via mustafa0x/quran-morphology).

Reconstructs every ayah by concatenating QAC morphology segments per word
and joining words with spaces, then compares against the database text.
Emits reports/base-text-manifest.json with checksums.

Exit 0 = 100% of 6,236 ayahs match the source reconstruction.
"""
import hashlib, json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/import/quran-morphology.txt"
DB = ROOT / "qaf.db"
OUT = ROOT / "reports/base-text-manifest.json"

LOC = re.compile(r"^(\d+):(\d+):(\d+):(\d+)\t([^\t]*)\t")

# --- reconstruct ayah text from source ---
words = defaultdict(str)          # (surah, ayah, word) -> concatenated segments
for line in SOURCE.open(encoding="utf-8"):
    m = LOC.match(line)
    if not m:
        continue
    s, a, w, _seg, arabic = int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5]
    words[(s, a, w)] += arabic

source_ayahs = defaultdict(dict)  # surah -> {ayah: text}
ayah_words = defaultdict(list)
for (s, a, w), text in sorted(words.items()):
    ayah_words[(s, a)].append((w, text))
for (s, a), ws in ayah_words.items():
    source_ayahs[s][a] = " ".join(t for _, t in sorted(ws))

# --- compare against DB ---
db = sqlite3.connect(DB)
rows = db.execute(
    "SELECT surah_id, ayah_number, text_uthmani FROM ayahs ORDER BY surah_id, ayah_number"
).fetchall()

mismatches = []
per_surah = defaultdict(hashlib.sha256)
for s, a, text in rows:
    src = source_ayahs.get(s, {}).get(a)
    if text != src:
        mismatches.append({"surah": s, "ayah": a,
                           "db": (text or "")[:60], "source": (src or "")[:60]})
    per_surah[s].update((text or "").encode("utf-8"))
    per_surah[s].update(b"\n")

full = hashlib.sha256()
for s in sorted(per_surah):
    full.update(per_surah[s].digest())

manifest = {
    "declared_source": "Quranic Arabic Corpus v0.4 (Kais Dukes, University of Leeds) "
                       "via github.com/mustafa0x/quran-morphology",
    "source_file": str(SOURCE.relative_to(ROOT)),
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "ayahs_in_db": len(rows),
    "ayahs_in_source": sum(len(v) for v in source_ayahs.values()),
    "ayahs_matching": len(rows) - len(mismatches),
    "mismatches": mismatches[:50],
    "mismatch_count": len(mismatches),
    "per_surah_sha256": {str(s): per_surah[s].hexdigest() for s in sorted(per_surah)},
    "full_text_sha256": full.hexdigest(),
    "pass": len(rows) == 6236 and not mismatches,
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))

print(f"ayahs: db={manifest['ayahs_in_db']} source={manifest['ayahs_in_source']} "
      f"matching={manifest['ayahs_matching']} mismatches={manifest['mismatch_count']}")
print(("PASS" if manifest["pass"] else "FAIL") + f" — manifest written to {OUT.relative_to(ROOT)}")
sys.exit(0 if manifest["pass"] else 1)
