#!/usr/bin/env python3
"""R1: load the marks-bearing quran.com/QPC Uthmani text into ayahs.text_qpc.

The QAC text (ayahs.text_uthmani, checksummed in base-text-manifest.json)
remains the alignment/morphology key. text_qpc is the rendering text and must
be letter-equivalent to it: after stripping annotation marks and normalizing
the known encoding conventions (RISKS.md R6), the two must agree on every ayah.

Emits reports/qpc-text-manifest.json. Exit 0 = loaded + letter-equivalent.
"""
import hashlib, json, re, sqlite3, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/reference/qurancom-uthmani.json"
DB = ROOT / "qaf.db"
OUT = ROOT / "reports/qpc-text-manifest.json"

# Annotation marks present only in the QPC text (never in QAC).
ANNOTATION = set("ۖۗۘۙۚۛ۝۞۩")

# R6 word-boundary conventions: QAC tokenizes بَعْدَ مَا as one word بَعْدَمَا in
# exactly these three ayahs; the printed mushaf (and QPC) write it as two.
# Letters are identical — compare these with spaces removed.
SPACE_EXCEPTIONS = {"2:181", "8:6", "13:37"}

def skeleton(text: str) -> str:
    """Reduce to a comparison skeleton: drop annotation marks, tatweel,
    combining marks (harakat, small letters, quranic signs), then normalize
    alif/hamza carrier variants that differ between the two conventions."""
    s = unicodedata.normalize("NFC", text)
    # R6: QAC seats the dagger alif on an alef-maksura in يَٰصَىٰحِبَىِ (12:39,
    # 12:41) where QPC — like the printed mushaf — puts it on the ṣād directly.
    # Dropping the seat letter before a dagger alif is uniform on both sides
    # (عَلَىٰ loses its ى identically in both texts, so equality is preserved).
    s = s.replace("ىٰ", "ٰ")
    out = []
    for ch in s:
        if ch in ANNOTATION or ch in "ـۥۦ":          # marks, tatweel, small waw/yeh
            continue
        if ch == "ٔ":
            # R6: QPC writes medial hamza as combining hamza-above on a tatweel
            # carrier where QAC uses standalone U+0621. NFC reorders it after
            # any harakah on the same carrier, so treat the combining mark
            # itself as the hamza letter. (Hamza on alif/waw/yeh carriers is
            # already NFC-composed into أ/ؤ/ئ and never reaches this branch.)
            out.append("ء")
            continue
        if unicodedata.combining(chr(ord(ch))):           # harakat + small signs
            continue
        out.append(ch)
    s = "".join(out)
    s = s.replace("آ", "ءا")               # alif-maddah == hamza + alif (QAC convention)
    s = re.sub(r"[أإٱ]", "ا", s)   # alif variants -> alif
    s = re.sub(r"[ؤئء]", "ء", s)          # hamza carriers -> hamza
    s = re.sub(r"\s+", " ", s).strip()
    return s

def main() -> int:
    verses = json.load(open(SRC, encoding="utf-8"))["verses"]
    db = sqlite3.connect(DB)

    loaded, diffs = 0, []
    for v in verses:
        s, a = map(int, v["verse_key"].split(":"))
        qpc = v["text_uthmani"]
        cur = db.execute(
            "UPDATE ayahs SET text_qpc=? WHERE surah_id=? AND ayah_number=?", (qpc, s, a))
        if cur.rowcount != 1:
            diffs.append({"ayah": v["verse_key"], "problem": "no matching ayahs row"})
            continue
        loaded += 1
        qac = db.execute(
            "SELECT text_uthmani FROM ayahs WHERE surah_id=? AND ayah_number=?", (s, a)
        ).fetchone()[0]
        sk_qpc, sk_qac = skeleton(qpc), skeleton(qac)
        if v["verse_key"] in SPACE_EXCEPTIONS:
            sk_qpc, sk_qac = sk_qpc.replace(" ", ""), sk_qac.replace(" ", "")
        if sk_qpc != sk_qac:
            diffs.append({"ayah": v["verse_key"],
                          "qac": sk_qac[:80], "qpc": sk_qpc[:80]})
    db.commit()

    null_rows = db.execute("SELECT COUNT(*) FROM ayahs WHERE text_qpc IS NULL").fetchone()[0]
    mark_counts = {}
    for (t,) in db.execute("SELECT text_qpc FROM ayahs"):
        for ch in t or "":
            if ch in ANNOTATION:
                mark_counts[f"U+{ord(ch):04X}"] = mark_counts.get(f"U+{ord(ch):04X}", 0) + 1

    manifest = {
        "declared_source": "quran.com API v4 /quran/verses/uthmani (QPC Uthmani text with waqf/structure marks)",
        "source_file": str(SRC.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
        "ayahs_loaded": loaded,
        "ayahs_null": null_rows,
        "annotation_mark_counts": dict(sorted(mark_counts.items())),
        "note_u06dd": "end-of-ayah marker is supplied at render time from ayah "
                      "boundaries (word_layout char_type='end' rows), not stored per ayah",
        "skeleton_mismatches": diffs[:50],
        "skeleton_mismatch_count": len(diffs),
        "pass": loaded == 6236 and null_rows == 0 and not diffs,
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"loaded={loaded} null={null_rows} skeleton_mismatches={len(diffs)}")
    print("marks:", manifest["annotation_mark_counts"])
    print(("PASS" if manifest["pass"] else "FAIL") + f" — {OUT.relative_to(ROOT)}")
    return 0 if manifest["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
