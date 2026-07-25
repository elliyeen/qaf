#!/usr/bin/env python3
"""R2: derive the Khalaf ʿan Ḥamzah data layer for the FULL Qurʾān (all 114
surahs, 6,236 ayahs). Pilot scope (TEST_CASE.md — page 1 = 1:1-7,
page 562 = 67:1-12, page 582 = 78:1-30) is signed off (100% agreement,
M1–M5 fixed, commit 1608271); this run widens the same engine to every surah.

Path per RISKS.md R2 ruling: derive from the Hafs base + qirāʾah rules; the
PDF is the independent oracle. EVERY divergence is one khalaf_deltas row with
a citation and status='candidate' — nothing is 'confirmed' until adjudicated
against the PDF by Abdullah (TEST_CASE.md Table 3).

Scope split (ruled 2026-07-05, full-run authorization):
  - Pattern rules (sakt, imālah-by-suffix/word-list, major/tāʾ idghām, edition
    idghām-nāqiṣ policy, surah-junction basmalah) are GENERIC — they scan
    every word in every ayah, so widening PILOT to the whole muṣḥaf is
    mechanical and adds no new scholarly claims.
  - STATIC (word-specific farsh al-ḥurūf vocalization deltas) stays FROZEN at
    its 6 pilot-scope, [VERIFY]-tagged entries. Extending it further requires
    a citable farsh source (a Shāṭibiyyah commentary or existing khilāf
    compilation) — not yet supplied. Do not add STATIC rows from memory.

ALL CITATIONS BELOW ARE FROM MEMORY AND MUST BE VERIFIED against a printed
Shāṭibiyyah before any status moves to 'confirmed'.

Produces:
  - khalaf_deltas rows (candidates, cited)
  - recitation_texts rows for recitation_id=2 (all 6,236 ayahs)
  - word_tajweed rows for recitation_id=2 (copied Hafs layer + Khalaf marks)
  - TAJWID_ADJUDICATION.md (the adjudication queue)
  - reports/khalaf-full-manifest.json
"""
import json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "qaf.db"
QUEUE = ROOT / "TAJWID_ADJUDICATION.md"
OUT = ROOT / "reports/khalaf-full-manifest.json"

_db_scope = sqlite3.connect(DB)
PILOT = [(s, 1, n) for s, n in
         _db_scope.execute("SELECT id, ayah_count FROM surahs ORDER BY id").fetchall()]
_db_scope.close()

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

# Pilot finding M5: imālah words the ىٰ-suffix detector cannot see.
# bare-match mode: 'contains' (جاء anywhere in the word: جَآءَنَا فَجَآءَ...)
# or 'equals'.
IMALAH_WORDS = [
    ("جاء", "contains",
     "Ḥamzah wa-Ibn Dhakwān: imālah of جاء (alif from yāʾ, ajwaf verb) — "
     "al-Shāṭibiyyah, bāb al-imālah [VERIFY line]"),
    ("الدنيا", "equals",
     "Ḥamzah wa-l-Kisāʾī: imālah of ٱلدُّنْيَا (dhawāt al-yāʾ, fuʿlā form) — "
     "al-Shāṭibiyyah, bāb al-imālah [VERIFY line]"),
]

# Pilot finding M2: Ḥamzah's major idghāms (kind='idgham', migration 0014).
# (giver bare form match, set of receiver first letters, citation)
MAJOR_IDGHAM = [
    ("قد", {"ج", "ذ", "ز", "س", "ش", "ص", "ض", "ظ"},
     "Ḥamzah: idghām of dāl of قَدْ into the following letter (جذزسشصضظ) — "
     "al-Shāṭibiyyah, bāb idghām dāl qad [VERIFY line + letter set]"),
    ("هل", {"ت", "ث"},
     "Ḥamzah wa-l-Kisāʾī: idghām of lām of هَلْ into tāʾ (هَلْ تَرَىٰ) — "
     "al-Shāṭibiyyah, bāb idghām hal wa-bal [VERIFY line + scope]"),
    ("بل", {"ت", "ث", "ز", "س", "ص", "ض", "ط", "ظ", "ن"},
     "Ḥamzah wa-l-Kisāʾī (varies by letter): idghām of lām of بَلْ — "
     "al-Shāṭibiyyah, bāb idghām hal wa-bal [VERIFY letter set per reader]"),
]

# Ḥamzah's idghām of feminine تْ into these receivers (فَكَانَتْ سَرَابًا 78:20,
# confirmed by the PDF; full letter set to verify).
TA_IDGHAM_RECEIVERS = {"ث", "ج", "ز", "س", "ص", "ظ"}
TA_IDGHAM_CITE = ("Ḥamzah: idghām of tāʾ al-taʾnīth into ثجزسصظ — "
                  "al-Shāṭibiyyah, bāb idghām ḥurūf qarubat makhārijuhā "
                  "[VERIFY line + exact letter set]")

# Pilot finding M1/M3 — the edition's idghām marking policy (adjudicated
# against pages 1/562/582): only idghām nāqiṣ (tanwīn/nūn-sākinah into و or
# ي), where the script prints NO shadda on the receiver, is colored — and
# BOTH giver and receiver are colored. Idghām kāmil (ل ر م ن receivers)
# always shows its shadda in the rasm, even across an ayah medallion
# (لِّنُخْرِجَ after ثَجَّاجًا ۝), and is never colored.
NAQIS_RECEIVERS = {"و", "ي"}

def bare(w):
    return "".join(c for c in w if not ("ً" <= c <= "ْ" or c == DAGGER))

def ends_sakin(w):
    """word ends in a sounded consonant with sukun, or tanwin (mafsul sakt scope)"""
    if w.endswith(SUKUN):
        return True
    tail = w[-2:]
    return any(t in TANWIN for t in tail)   # covers ـًا / ـagain forms

def final_nun_sakin(w):
    """word ends in nūn that is sākin (explicit sukūn or bare word-final)"""
    b = bare(w)
    if not b.endswith("ن"):
        return False
    tail = w[w.rfind("ن") + 1:]
    return all(c in (SUKUN, "") for c in tail)


def first_base(w):
    for c in w:
        if "ء" <= c <= "ي" or c == "ٱ":
            return "ا" if c == "ٱ" else c
    return ""


def has_tanwin(w):
    return any(c in TANWIN for c in w)


def detect(surah, ayah, words, next_first=None, surah_ends=False):
    """Rule-engine candidates for Khalaf-specific annotations.

    next_first: (position-key, word) of the NEXT ayah's first word — mafsul
    sakt and idghām pairs continue across the ayah medallion (pilot M5).
    surah_ends: this ayah closes its surah — Ḥamzah joins the next surah
    without basmalah; the edition marks the junction with sakt (78:30 عذابا).
    """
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
        # sakt on mafsul: word-final sakin + next word starts with hamzat
        # qat'. The pair continues across the ayah medallion (M5) — the
        # giver carries the mark; receivers are not colored by the edition.
        nxt = words[i + 1][1] if i + 1 < len(words) else \
            (next_first[1] if next_first else None)
        if nxt is not None and ends_sakin(w) and nxt[0] in HAMZA_QAT:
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
        # imalah word list (M5: جاء forms, الدنيا) — normalize alef variants
        # so جَآءَ (alef-maddah) and ٱلدُّنْيَا (alef-wasla) match plain-alef frags
        # QAC decomposes آ as ا + combining maddah U+0653 (outside bare()'s
        # harakat range); strip maddah/hamza combiners too
        nb = "".join(c for c in bare(w) if c not in "ٓٔ") \
            .replace("ٱ", "ا").replace("آ", "ا")
        for frag, mode, cite in IMALAH_WORDS:
            if (mode == "contains" and frag in nb) or \
                    (mode == "equals" and nb == frag):
                found.append((pos, "imalah", f"imālah on {w}", cite))
        # major idghām (M2): giver word + specific receiver first letter
        if nxt is not None:
            b = bare(w)
            for giver, receivers, cite in MAJOR_IDGHAM:
                if (b == giver or b.endswith(giver)) and \
                        first_base(nxt) in receivers:
                    found.append((pos, "idgham",
                                  f"idghām: {w} ← {nxt}", cite))
            # feminine تْ giver (فَكَانَتْ سَرَابًا)
            if w.endswith("ت" + SUKUN) and first_base(nxt) in TA_IDGHAM_RECEIVERS:
                found.append((pos, "idgham",
                              f"idghām tāʾ al-taʾnīth: {w} ← {nxt}",
                              TA_IDGHAM_CITE))
    # junction sakt: last word of a surah-final ayah (Ḥamzah joins the next
    # surah without basmalah; this edition marks the junction with sakt).
    # NOT after al-Fātiḥah: the PDF (page 1, the khulf oracle per this
    # file's methodology) leaves ٱلضَّآلِّينَ unmarked — [VERIFY the fiqh of
    # the Fātiḥah→Baqarah junction for Ḥamzah].
    if surah_ends and words and surah != 1:
        pos, w = words[-1]
        found.append((pos, "sakt",
                      f"sakt at surah junction after {w}",
                      "Ḥamzah bayn al-sūratayn: waṣl or sakt without basmalah "
                      "— this edition marks sakt (al-Shāṭibiyyah, bāb "
                      "al-basmalah) [VERIFY]"))
    return found


def edition_idgham_pairs(words, next_first):
    """M1/M3 — idghām nāqiṣ pairs the edition colors on BOTH sides:
    giver ends in tanwīn or sākin nūn, receiver starts with و or ي.
    Returns [(giver_pos, receiver_key)] where receiver_key is a position in
    this ayah or the ('next', position) of the next ayah's first word."""
    pairs = []
    seq = list(words) + ([next_first] if next_first else [])
    for i in range(len(words)):
        pos, w = words[i]
        if i + 1 >= len(seq):
            break
        npos, nw = seq[i + 1]
        if (has_tanwin(w) or final_nun_sakin(w)) and \
                first_base(nw) in NAQIS_RECEIVERS:
            pairs.append((pos, npos))
    return pairs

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

        # 2. rule-engine candidates (sakt / imalah / major idgham)
        nxt_row = db.execute(
            "SELECT arabic FROM words WHERE surah=? AND ayah=? AND position=1",
            (surah, ayah + 1)).fetchone()
        next_first = ((ayah + 1, 1), nxt_row[0]) if nxt_row else None
        ayah_count = db.execute(
            "SELECT ayah_count FROM surahs WHERE id=?", (surah,)).fetchone()[0]
        for pos, kind, desc, cite in detect(surah, ayah, words, next_first,
                                            surah_ends=(ayah == ayah_count)):
            add_delta(surah, ayah, pos, kind, dict(words)[pos], desc, cite)
            rule = "idgham_bila_ghunnah" if kind == "idgham" else kind
            db.execute(
                "INSERT OR REPLACE INTO word_tajweed VALUES (2,?,?,?,?,"
                "'khalaf-delta',?)", (surah, ayah, pos, rule, cite))
            if kind == "idgham":
                # the receiving word is colored too (M2 pairs: قَدْ جَآءَنَا…)
                rpos = pos + 1 if any(p == pos + 1 for p, _ in words) else None
                if rpos:
                    db.execute(
                        "INSERT OR REPLACE INTO word_tajweed VALUES (2,?,?,?,"
                        "'idgham_bila_ghunnah','khalaf-delta',?)",
                        (surah, ayah, rpos, cite + " (receiving word)"))

        # 2b. edition-policy idghām nāqiṣ pairs (M1/M3) — both sides colored
        for gpos, rkey in edition_idgham_pairs(words, next_first):
            note = "edition policy: idgham naqis pair (giver+receiver colored)"
            db.execute(
                "INSERT OR REPLACE INTO word_tajweed VALUES (2,?,?,?,"
                "'idgham_ghunnah','edition-policy',?)",
                (surah, ayah, gpos, note))
            if isinstance(rkey, int):
                db.execute(
                    "INSERT OR REPLACE INTO word_tajweed VALUES (2,?,?,?,"
                    "'idgham_ghunnah','edition-policy',?)",
                    (surah, ayah, rkey, note))
            else:
                db.execute(
                    "INSERT OR REPLACE INTO word_tajweed VALUES (2,?,?,?,"
                    "'idgham_ghunnah','edition-policy',?)",
                    (surah, rkey[0], rkey[1], note))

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
    "# TAJWID_ADJUDICATION — Khalaf ʿan Ḥamzah delta queue (full Qur'an)",
    "",
    "Every row is a **candidate** derived from qirāʾah rules (RISKS.md R2 path).",
    "Nothing is 'confirmed' until Abdullah adjudicates it against the",
    "PDF (`data/reference/khalaf-an-hamzah.pdf`). Citations are from memory and",
    "MUST be verified against a printed Shāṭibiyyah — [VERIFY] marks each one.",
    "STATIC farsh entries are frozen at the 6 pilot-scope words; pattern-rule",
    "candidates (sakt/imālah/idghām/basmalah) now span all 114 surahs.",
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
    "scope": "full Qur'an (114 surahs, 6236 ayahs)",
    "khalaf_delta_candidates": delta_rows,
    "recitation_texts_rows": text_rows,
    "word_tajweed_rows_rec2":
        db.execute("SELECT COUNT(*) FROM word_tajweed WHERE recitation_id=2").fetchone()[0],
    "by_kind": dict(db.execute(
        "SELECT kind, COUNT(*) FROM khalaf_deltas GROUP BY kind").fetchall()),
    "problems": problems,
    "adjudication_queue": str(QUEUE.relative_to(ROOT)),
    "note": "STATIC farsh list frozen at pilot's 6 entries — pattern rules "
            "widened to all 114 surahs; further farsh entries need a citable "
            "source before being added",
    "pass": not problems and text_rows == 6236 and delta_rows > 0,
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
print(f"deltas={delta_rows} texts={text_rows} "
      f"word_tajweed(rec2)={manifest['word_tajweed_rows_rec2']} by_kind={manifest['by_kind']}")
if problems: print("PROBLEMS:", problems)
print(("PASS" if manifest["pass"] else "FAIL") + f" — {OUT.relative_to(ROOT)}")
sys.exit(0 if manifest["pass"] else 1)
