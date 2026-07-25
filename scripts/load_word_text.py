#!/usr/bin/env python3
"""R1 (migration 0013): load per-word QPC rendering text into word_layout.text.

Authority: ayahs.text_qpc (loaded and letter-verified by load_qpc_text.py).
Word tokens are DERIVED from it by splitting on spaces and re-attaching the
annotation tokens the mushaf prints as standalone glyphs:
  * rub al-hizb ۞ prefixes the word that follows it;
  * waqf signs / saktah ۜ / sajdah ۩ suffix the word before them;
  * the four QAC one-word-per-two-rasm-units cases are re-merged with an
    internal space (بَعْدَ مَا in 2:181/8:6/13:37, إِلْ يَاسِينَ in 37:130),
    matching QAC's space-bearing single word at one layout position.
'end' rows get the ayah number in Arabic-Indic digits (the ۝ medallion text).

The quran.com per-page word file (qurancom-page-lines.json) is used only as an
independent cross-check; known defects in it are reported, not adopted (e.g.
11:13 word 3 spells ٱفْتَرَىٰهُ with plain alif there).

Checks (all must hold; exit 1 otherwise):
  1. Every ayah's derived token count equals its QAC words-table count.
  2. Per position, token letters match the QAC word (shared R6 skeleton,
     spaces ignored) — a per-word rasm gate, stronger than the ayah-level one.
  3. All 83,665 word_layout rows updated, none null.
  4. Annotation-mark inventory over stored tokens equals text_qpc inventory.
  5. Cross-check vs qurancom-page-lines.json tokens: skeleton drift is
     reported per word; drift is informational unless it exceeds 10 words.

Emits reports/word-text-manifest.json.
"""
import hashlib, json, sqlite3, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from load_qpc_text import ANNOTATION, skeleton  # shared R6 normalizer

ROOT = Path(__file__).resolve().parent.parent
SRC_XCHECK = ROOT / "data/reference/qurancom-page-lines.json"
DB = ROOT / "qaf.db"
OUT = ROOT / "reports/word-text-manifest.json"

SAKTAH, SAJDAH, RUB = "ۜ", "۩", "۞"
ATTACHABLE = ANNOTATION | {SAKTAH}
EASTERN = "٠١٢٣٤٥٦٧٨٩"

# QAC joins two rasm units into one word position in exactly these ayahs
# (0-based token index of the first unit after standalone-mark attachment):
# بَعْدَ مَا in 2:181/8:6/13:37 and إِلْ يَاسِينَ in 37:130.
BADAMA_MERGES = {"2:181": 2, "8:6": 3, "13:37": 7, "37:130": 2}


def eastern(n: int) -> str:
    return "".join(EASTERN[int(d)] for d in str(n))


def render_tokens(text_qpc: str, key: str) -> list[str]:
    """Split an ayah's QPC text into per-QAC-position rendering tokens."""
    out = []
    for t in text_qpc.split():
        if t == RUB:
            out.append(t)            # joined to the NEXT word below
        elif all(c in ATTACHABLE for c in t):
            if not out:
                raise ValueError(f"{key}: leading mark token {t!r}")
            out[-1] = f"{out[-1]} {t}"
        else:
            if out and out[-1] == RUB:
                out[-1] = f"{RUB} {t}"
            else:
                out.append(t)
    if key in BADAMA_MERGES:
        i = BADAMA_MERGES[key]
        out[i:i + 2] = [f"{out[i]} {out[i + 1]}"]
    # strip Unicode format chars (stray RLM etc.) — no content, breaks compares
    return ["".join(c for c in t if unicodedata.category(c) != "Cf") for t in out]


def main() -> int:
    db = sqlite3.connect(DB)
    problems, updates = [], []

    qac_words = {}
    for s, a, p, ar in db.execute(
            "SELECT surah, ayah, position, arabic FROM words"):
        qac_words[(s, a, p)] = ar

    for s, a, qpc in db.execute(
            "SELECT surah_id, ayah_number, text_qpc FROM ayahs ORDER BY surah_id, ayah_number"):
        key = f"{s}:{a}"
        toks = render_tokens(qpc, key)
        n_qac = db.execute(
            "SELECT COUNT(*) FROM words WHERE surah=? AND ayah=?", (s, a)).fetchone()[0]
        if len(toks) != n_qac:                                   # check 1
            problems.append({"ayah": key, "problem":
                             f"token count {len(toks)} != QAC words {n_qac}"})
            continue
        for i, t in enumerate(toks, start=1):
            qac = qac_words.get((s, a, i))
            if skeleton(t).replace(" ", "") != skeleton(qac).replace(" ", ""):
                problems.append({"word": f"{key}:{i}", "problem": "letter mismatch",
                                 "token": t, "qac": qac})        # check 2
            updates.append((t, s, a, i))
        updates.append((eastern(a), s, a, len(toks) + 1))        # 'end' row

    db.executemany(
        "UPDATE word_layout SET text=? WHERE surah=? AND ayah=? AND position=?",
        updates)
    db.commit()

    nulls = db.execute(
        "SELECT COUNT(*) FROM word_layout WHERE text IS NULL").fetchone()[0]
    unmatched = db.execute(
        "SELECT changes()").fetchone()  # not reliable across executemany; recount:
    total_rows = db.execute("SELECT COUNT(*) FROM word_layout").fetchone()[0]

    def inventory(rows):
        counts = {}
        for (t,) in rows:
            for ch in t or "":
                if ch in ANNOTATION:
                    counts[f"U+{ord(ch):04X}"] = counts.get(f"U+{ord(ch):04X}", 0) + 1
        return counts

    inv_words = inventory(db.execute(
        "SELECT text FROM word_layout WHERE char_type='word'"))
    inv_ayahs = inventory(db.execute("SELECT text_qpc FROM ayahs"))
    if inv_words != inv_ayahs:                                   # check 4
        problems.append({"problem": "annotation-mark inventory mismatch",
                         "words": inv_words, "ayahs": inv_ayahs})

    # check 5 — cross-check against the quran.com per-word file (informational)
    drift = []
    pages = json.load(open(SRC_XCHECK, encoding="utf-8"))
    src_words = {e["key"]: e["text"] for entries in pages.values()
                 for e in entries if e["type"] == "word"}
    for (t, s, a, p) in updates:
        k = f"{s}:{a}:{p}"
        if k in src_words and skeleton(src_words[k]).replace(" ", "") \
                != skeleton(t).replace(" ", ""):
            drift.append({"word": k, "ours": t, "qurancom": src_words[k]})
    if len(drift) > 10:
        problems.append({"problem": f"source drift too large: {len(drift)} words"})

    manifest = {
        "authority": "ayahs.text_qpc (see qpc-text-manifest.json) — tokens derived, "
                     "not copied from the per-word file",
        "cross_check_file": str(SRC_XCHECK.relative_to(ROOT)),
        "cross_check_sha256": hashlib.sha256(SRC_XCHECK.read_bytes()).hexdigest(),
        "rows_total": total_rows,
        "rows_updated": len(updates),
        "rows_null_after": nulls,
        "annotation_mark_counts": inv_words,
        "qurancom_word_drift": drift[:20],
        "qurancom_word_drift_count": len(drift),
        "problems": problems[:50],
        "problem_count": len(problems),
        "pass": len(updates) == total_rows == 83665 and nulls == 0 and not problems,
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"updated={len(updates)}/{total_rows} null={nulls} "
          f"problems={len(problems)} qurancom_drift={len(drift)}")
    print(("PASS" if manifest["pass"] else "FAIL") + f" — {OUT.relative_to(ROOT)}")
    return 0 if manifest["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
