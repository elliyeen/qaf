#!/usr/bin/env python3
"""R1: project char-offset tajweed_spans onto word-level classification
(word_tajweed) for recitation 1 (Hafs).

recitation_texts.text (rec 1) is byte-identical to ayahs.text_uthmani (QAC),
whose space-split tokens correspond 1:1 to QAC word positions (proven by the
word_layout import: 77,429 words, 0 per-ayah mismatches). Each span is
assigned to every word whose character range it overlaps.

Old spans are retained (RISKS.md R1) until the word-level layer passes the
PDF gate. Emits reports/word-tajweed-manifest.json. Exit 0 = every span
assigned to >=1 word and token counts match the words table everywhere.
"""
import json, sqlite3, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "qaf.db"
OUT = ROOT / "reports/word-tajweed-manifest.json"

db = sqlite3.connect(DB)

# QAC words per ayah — ground truth for tokenization. A word's text may
# contain an internal space (37:130 إِلْ يَاسِينَ is one QAC word written as two
# graphic words), so ranges are built by walking the ayah text word-by-word
# rather than splitting on spaces.
qac_words = {}
for s, a, pos, arabic in db.execute(
        "SELECT surah, ayah, position, arabic FROM words ORDER BY surah, ayah, position"):
    qac_words.setdefault((s, a), []).append((pos, arabic))

token_mismatches, orphan_spans, inserted = [], [], 0
rule_counts = Counter()
spans_total = 0

rows = db.execute("""
    SELECT rt.surah_id, rt.ayah_number, rt.text, ts.start_index, ts.length, ts.rule
    FROM tajweed_spans ts
    JOIN recitation_texts rt ON rt.id = ts.recitation_text_id
    WHERE rt.recitation_id = 1
    ORDER BY rt.surah_id, rt.ayah_number, ts.start_index
""").fetchall()

# Precompute word ranges per ayah once.
ranges_cache = {}
def word_ranges(s, a, text):
    key = (s, a)
    if key not in ranges_cache:
        ranges, cursor, ok = [], 0, True
        for pos, arabic in qac_words.get(key, []):
            if text[cursor:cursor + len(arabic)] != arabic:
                ok = False
                break
            ranges.append((pos, cursor, cursor + len(arabic)))
            cursor += len(arabic) + 1          # skip separating space
        if not ok or cursor - 1 != len(text):
            token_mismatches.append({"ayah": f"{s}:{a}",
                                     "aligned_words": len(ranges),
                                     "qac_words": len(qac_words.get(key, []))})
        ranges_cache[key] = ranges
    return ranges_cache[key]

for s, a, text, start, length, rule in rows:
    spans_total += 1
    end = start + length
    hit = False
    for pos, w_start, w_end in word_ranges(s, a, text):
        if w_start < end and start < w_end:      # overlap
            cur = db.execute(
                "INSERT OR IGNORE INTO word_tajweed "
                "(recitation_id, surah, ayah, position, rule, source) "
                "VALUES (1, ?, ?, ?, ?, 'span-derived')", (s, a, pos, rule))
            inserted += cur.rowcount
            rule_counts[rule] += cur.rowcount
            hit = True
    if not hit:
        orphan_spans.append({"ayah": f"{s}:{a}", "start": start,
                             "length": length, "rule": rule})
db.commit()

total_rows = db.execute(
    "SELECT COUNT(*) FROM word_tajweed WHERE recitation_id=1").fetchone()[0]

manifest = {
    "derivation": "tajweed_spans (char offsets, recitation 1) -> word_tajweed "
                  "(word-level, QAC positions) by character-range overlap",
    "spans_processed": spans_total,
    "word_rule_rows": total_rows,
    "rows_inserted": inserted,
    "per_rule": dict(sorted(rule_counts.items())),
    "orphan_spans": orphan_spans[:20],
    "orphan_span_count": len(orphan_spans),
    "token_mismatches": token_mismatches[:20],
    "token_mismatch_count": len(token_mismatches),
    "pass": not orphan_spans and not token_mismatches and spans_total > 0,
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
print(f"spans={spans_total} word-rule rows={total_rows} "
      f"orphans={len(orphan_spans)} token_mismatches={len(token_mismatches)}")
print(("PASS" if manifest["pass"] else "FAIL") + f" — {OUT.relative_to(ROOT)}")
sys.exit(0 if manifest["pass"] else 1)
