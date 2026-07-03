#!/usr/bin/env python3
"""R2: derive the Khalaf ʿan Ḥamzah data layer for the PILOT pages only
(TEST_CASE.md — page 1 = 1:1-7, page 562 = 67:1-12, page 582 = 78:1-30).

Path per RISKS.md R2 ruling: derive from the Hafs base + qirāʾah rules; the
PDF is the independent oracle. EVERY divergence is one khalaf_deltas row with
a citation and status='candidate' — nothing is 'confirmed' until adjudicated
against the PDF by Abdullah (TEST_CASE.md Table 3).

ALL CITATIONS BELOW ARE FROM MEMORY AND MUST BE VERIFIED against a printed
Shāṭibiyyah before any status moves to 'confirmed'. The full 604-page
derivation stays gated on pilot sign-off.

Produces:
  - khalaf_deltas rows (candidates, cited)
  - recitation_texts rows for recitation_id=2 (pilot ayahs)
  - word_tajweed rows for recitation_id=2 (copied Hafs layer + Khalaf marks)
  - TAJWID_ADJUDICATION.md (the adjudication queue)
  - reports/khalaf-pilot-manifest.json
"""
import json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "qaf.db"
QUEUE = ROOT / "TAJWID_ADJUDICATION.md"
OUT = ROOT / "reports/khalaf-pilot-manifest.json"

PILOT = [(1, 1, 7), (67, 1, 12), (78, 1, 30)]   # (surah, first ayah, last ayah)

DAGGER, SHADDA, SUKUN = "ٰ", "ّ", "ْ"
KASRA, DAMMA = "ِ", "ُ"
TANWIN = {"ً", "ٌ", "ٍ"}
HAMZA_QAT = {"ء", "آ", "أ", "إ"}   # ء آ أ إ (word-initial qat')

# ── word-level transforms for farsh/vocalization deltas ──────────────────────
def strip_dagger(w):     # مَٰلِكِ -> مَلِكِ ; لَّٰبِثِينَ -> لَّبِثِينَ
    return w.replace(DAGGER, "")

def ha_damma(w):         # عَلَيْهِمْ -> عَلَيْهُمْ
    return w.replace("هِ", "هُ")

def tafawwut(w):         # تَفَٰوُتٍ -> تَفَوُّتٍ (drop dagger, shaddah on waw)
    return w.replace(DAGGER, "").replace("وُ", "و" + SHADDA + DAMMA)

# ── static deltas (farsh + usul that are word-specific) ──────────────────────
# (surah, ayah, hafs word to match, transform|None, kind, khalaf description, citation)
STATIC = [
    (1, 4, "مَٰلِكِ", strip_dagger, "vocalization", "مَلِكِ",
     "al-Shāṭibiyyah, farsh Umm al-Qurʾān: مالك بالألف لعاصم والكسائي — "
     "Ḥamzah (Khalaf) reads مَلِكِ without alif [VERIFY line]"),
    (1, 6, "ٱلصِّرَٰطَ", None, "ishmam", "ishmām al-ṣād zāyan",
     "al-Shāṭibiyyah, farsh Umm al-Qurʾān: الصراط — Khalaf ʿan Ḥamzah with "
     "ishmām of ṣād toward zāy [VERIFY line]"),
    (1, 7, "صِرَٰطَ", None, "ishmam", "ishmām al-ṣād zāyan",
     "same rule as 1:6 (صراط wherever it occurs) [VERIFY]"),
    (1, 7, "عَلَيْهِمْ", ha_damma, "vocalization", "عَلَيْهُمْ",
     "al-Shāṭibiyyah, usul: عليهم/إليهم/لديهم بضم الهاء لحمزة وصلاً ووقفاً "
     "[VERIFY line]"),
    (67, 3, "تَفَٰوُتٍ", tafawwut, "vocalization", "تَفَوُّتٍ",
     "al-Shāṭibiyyah, farsh al-Mulk: تفاوت بالقصر وتشديد الواو لحمزة "
     "والكسائي [VERIFY line]"),
    (78, 23, "لَّٰبِثِينَ", strip_dagger, "vocalization", "لَّبِثِينَ",
     "al-Shāṭibiyyah, farsh ʿAmma: لابثين بغير ألف لحمزة [VERIFY line + "
     "whether al-Kisāʾī shares it]"),
]

# surah-junction basmalah: Ḥamzah joins consecutive surahs without basmalah.
BASMALAH = [
    (67, 1, "al-Shāṭibiyyah, bāb al-basmalah: Ḥamzah joins consecutive "
            "sūrahs (Mulk follows Taḥrīm) without basmalah [VERIFY]"),
    (78, 1, "al-Shāṭibiyyah, bāb al-basmalah: Ḥamzah joins consecutive "
            "sūrahs (Nabaʾ follows Mursalāt) without basmalah [VERIFY]"),
]

# imalah detector exclusions (rasm ends ىٰ but Ḥamzah does not do imālah kubrā)
IMALAH_EXCLUDE = {"على", "الى", "حتى", "لدى"}

def bare(w):
    return "".join(c for c in w if not ("ً" <= c <= "ْ" or c == DAGGER))

def ends_sakin(w):
    """word ends in a sounded consonant with sukun, or tanwin (mafsul sakt scope)"""
    if w.endswith(SUKUN):
        return True
    tail = w[-2:]
    return any(t in TANWIN for t in tail)   # covers ـًا / ـagain forms

def detect(surah, ayah, words):
    """Rule-engine candidates for Khalaf-specific annotations."""
    found = []
    for i, (pos, w) in enumerate(words):
        # sakt on أل + hamza inside the word (e.g. ٱلْأَرْضَ)
        j = w.find("ٱل" + SUKUN)
        if j >= 0 and len(w) > j + 3 and w[j + 3] in HAMZA_QAT:
            found.append((pos, "sakt", f"sakt on أل before hamzah in {w}",
                          "Khalaf ʿan Ḥamzah: sakt on أل before hamz "
                          "(al-Shāṭibiyyah, bāb waqf Ḥamzah wa-Hishām) [VERIFY]"))
        # sakt on شيء
        if "شَىْء" in w or "شَيْء" in w:
            found.append((pos, "sakt", f"sakt on شيء: {w}",
                          "Khalaf ʿan Ḥamzah: sakt on شيء (al-Shāṭibiyyah) [VERIFY]"))
        # sakt on mafsul: word-final sakin + next word starts with hamzat qat'
        if i + 1 < len(words):
            nxt = words[i + 1][1]
            if ends_sakin(w) and nxt[0] in HAMZA_QAT:
                found.append((pos, "sakt",
                              f"sakt (mafsul) at {w} ← {nxt}",
                              "Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — "
                              "bi-khulf per Shāṭibiyyah; PDF decides which way this "
                              "edition prints [VERIFY]"))
        # imalah kubra on final ىٰ (e.g. تَرَىٰ) — excluding prepositions
        if w.endswith("ى" + DAGGER) and bare(w) not in IMALAH_EXCLUDE:
            found.append((pos, "imalah", f"imālah kubrā on {w}",
                          "Ḥamzah wa-l-Kisāʾī: imālah of alif from yāʾ "
                          "(al-Shāṭibiyyah, bāb al-imālah) [VERIFY scope]"))
    return found

# ── main ──────────────────────────────────────────────────────────────────────
db = sqlite3.connect(DB)
db.execute("DELETE FROM khalaf_deltas")
db.execute("DELETE FROM recitation_texts WHERE recitation_id=2")
db.execute("DELETE FROM word_tajweed WHERE recitation_id=2")

problems, delta_rows, text_rows, tajweed_rows = [], 0, 0, 0

def add_delta(s, a, pos, kind, hafs, khalaf, citation):
    global delta_rows
    db.execute(
        "INSERT INTO khalaf_deltas (surah, ayah, position, kind, hafs, khalaf,"
        " citation, status) VALUES (?,?,?,?,?,?,?, 'candidate')",
        (s, a, pos, kind, hafs, khalaf, citation))
    delta_rows += 1

for surah, a0, a1 in PILOT:
    for ayah in range(a0, a1 + 1):
        words = db.execute(
            "SELECT position, arabic FROM words WHERE surah=? AND ayah=? "
            "ORDER BY position", (surah, ayah)).fetchall()
        if not words:
            problems.append(f"{surah}:{ayah}: no words"); continue

        # 1. static farsh/vocalization deltas -> transformed words
        transformed = dict(words)
        for (ds, da, hafs_w, fn, kind, desc, cite) in STATIC:
            if (ds, da) != (surah, ayah):
                continue
            # match on bare skeleton: combining-mark order differs between
            # sources, letters are what identify the word
            hits = [(p, w) for p, w in words if bare(w) == bare(hafs_w)]
            if not hits:
                problems.append(f"{surah}:{ayah}: static delta word {hafs_w} not found")
                continue
            for p, w in hits:
                add_delta(surah, ayah, p, kind, w,
                          fn(w) if fn else desc, cite)
                if fn:
                    transformed[p] = fn(w)
                else:  # annotation-only (ishmam): word_tajweed row
                    db.execute(
                        "INSERT OR IGNORE INTO word_tajweed VALUES (2,?,?,?,?,"
                        "'khalaf-delta',?)", (surah, ayah, p, kind, cite))

        # 2. rule-engine candidates (sakt / imalah)
        for pos, kind, desc, cite in detect(surah, ayah, words):
            add_delta(surah, ayah, pos, kind, dict(words)[pos], desc, cite)
            db.execute(
                "INSERT OR IGNORE INTO word_tajweed VALUES (2,?,?,?,?,"
                "'khalaf-delta',?)", (surah, ayah, pos, kind, cite))

        # 3. Khalaf recitation text = transformed words joined
        text = " ".join(transformed[p] for p, _ in words)
        db.execute(
            "INSERT INTO recitation_texts (recitation_id, surah_id, ayah_number,"
            " text, source) VALUES (2,?,?,?,"
            "'derived: hafs + khalaf rules (PILOT — pending adjudication)')",
            (surah, ayah, text))
        text_rows += 1

        # 4. copy the Hafs word-level tajwid layer (shared rules)
        cur = db.execute(
            "INSERT OR IGNORE INTO word_tajweed "
            "SELECT 2, surah, ayah, position, rule, 'span-derived', note "
            "FROM word_tajweed WHERE recitation_id=1 AND surah=? AND ayah=?",
            (surah, ayah))
        tajweed_rows += cur.rowcount

for s, a, cite in BASMALAH:
    add_delta(s, a, None, "basmalah",
              "basmalah printed at surah head (Hafs convention)",
              "no basmalah — Hamzah joins consecutive surahs", cite)

db.commit()

# ── adjudication queue ────────────────────────────────────────────────────────
rows = db.execute(
    "SELECT id, surah, ayah, position, kind, hafs, khalaf, citation, status "
    "FROM khalaf_deltas ORDER BY surah, ayah, position").fetchall()
lines = [
    "# TAJWID_ADJUDICATION — Khalaf ʿan Ḥamzah delta queue (pilot scope)",
    "",
    "Every row is a **candidate** derived from qirāʾah rules (RISKS.md R2 path).",
    "Nothing is applied beyond the pilot until Abdullah confirms it against the",
    "PDF (`data/reference/khalaf-an-hamzah.pdf`). Citations are from memory and",
    "MUST be verified against a printed Shāṭibiyyah — [VERIFY] marks each one.",
    "",
    "Rulings: edit `khalaf_deltas.status` → 'confirmed' or 'rejected', then",
    "re-run `scripts/derive_khalaf.py` consumers. Madd lengths (Ḥamzah reads",
    "muttasil/munfasil bi-l-tul) are a class-level difference, not per-word",
    "rows; waqf-specific Ḥamzah hamz changes (tashil etc.) apply at pause sites",
    "only and are deferred to rendering — both noted here so the pilot's ΔE",
    "diff explains them if the PDF marks them.",
    "",
    "| ID | Ayah | Word | Kind | Hafs | Khalaf | Citation | Status |",
    "|----|------|------|------|------|--------|----------|--------|",
]
for (i, s, a, p, kind, hafs, khalaf, cite, status) in rows:
    lines.append(f"| ADJ-{i:03d} | {s}:{a} | {p if p else '—'} | {kind} "
                 f"| {hafs} | {khalaf} | {cite} | PENDING — Abdullah |")
QUEUE.write_text("\n".join(lines) + "\n")

manifest = {
    "scope": [f"{s}:{a0}-{a1}" for s, a0, a1 in PILOT],
    "khalaf_delta_candidates": delta_rows,
    "recitation_texts_rows": text_rows,
    "word_tajweed_rows_rec2":
        db.execute("SELECT COUNT(*) FROM word_tajweed WHERE recitation_id=2").fetchone()[0],
    "by_kind": dict(db.execute(
        "SELECT kind, COUNT(*) FROM khalaf_deltas GROUP BY kind").fetchall()),
    "problems": problems,
    "adjudication_queue": str(QUEUE.relative_to(ROOT)),
    "note": "full 604-page derivation gated on pilot sign-off (TEST_CASE.md)",
    "pass": not problems and text_rows == 49 and delta_rows > 0,
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
print(f"deltas={delta_rows} texts={text_rows} "
      f"word_tajweed(rec2)={manifest['word_tajweed_rows_rec2']} by_kind={manifest['by_kind']}")
if problems: print("PROBLEMS:", problems)
print(("PASS" if manifest["pass"] else "FAIL") + f" — {OUT.relative_to(ROOT)}")
sys.exit(0 if manifest["pass"] else 1)
