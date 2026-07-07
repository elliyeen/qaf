# RISKS — Phase 0.75 Register
**Date:** 2026-07-03 · **Status:** awaiting user review — no Phase 1 feature code before sign-off.

Buckets per MISSION.md: (a) coloring disagreement · (b) expected riwāyah divergence · (c) genuine text error.

---

## R1 — Base text carries zero Madani annotation marks · HIGH · decision needed

**Finding:** `ayahs.text_uthmani` (QAC-derived Hafs) has 61 codepoints and is missing all
9 required annotation marks: the six waqf signs (U+06D6–06DB), end-of-āyah ۝ (U+06DD),
rubʿ al-ḥizb ۞ (U+06DE), sajdah ۩ (U+06E9). See `reports/char-inventory.md`.
The quran.com Uthmani text (already downloaded, `data/reference/qurancom-verses.json`)
carries all of them; after normalizing encoding conventions the two texts are otherwise
identical (see R6).

**Blast radius:** page-true rendering needs these marks; tajweed_spans (54,875 rows) are
*character offsets* into the current text — swapping text silently invalidates every span.

**Proposed mitigation (recommendation):** move the tajwīd layer from char-offset spans to
**word-level classification** keyed (surah, ayah, position). This matches the Ground-Truth
Protocol (which compares word-level color classes against the PDF) and makes the layer
independent of text encoding. Then adopt the marks-bearing QPC/quran.com text as the
rendering text. Old spans are retained until the word-level layer passes the PDF gate.

## R2 — No machine-readable Khalaf data layer exists anywhere · HIGH · path decision

**Finding:** QUL/Tarteel state all scripts, layouts, and recitations are **Hafs-only**
today (riwāyah support "planned"). KFGQPC digital publications: no Khalaf muṣḥaf found.
Printed color-coded Khalaf muṣḥafs exist (islamweb's online Khalaf muṣḥaf — almost
certainly our PDF's source, matching our legend hex values; Dar al-Maʿrifah Tajweed
Quran in Khalaf).

**Decision (per Open Problem 1):** primary layer = **derive from Hafs base + Khalaf
qirāʾah rules, verified against the PDF** — not extracted from the PDF. Reason: scan
extraction alone inherits compression/color noise as data; derivation produces clean,
explainable data (every mark carries a rule citation) and the PDF remains an independent
oracle. Expected error mode: rule-engine blind spots surface as bucket-(a) diffs in
stare-and-compare, which is exactly what the 99.9% gate is for.

## R3 — The Khalaf delta is large and systematic · MEDIUM

Khalaf ʿan Ḥamzah differs from Hafs in more than coloring: saktāt (e.g., on sākin before
hamza in defined cases), hamza changes in waqf, ishmām/imālah/taqlīl sites, no basmalah
between consecutive sūrahs, plus rasm/vocalization mark differences. Every one of these
appears in stare-and-compare as a bucket-(b) diff and must be logged **with its rule
citation** (Shāṭibiyyah/Ṭayyibah reference) in `TAJWID_ADJUDICATION.md`. Risk: volume —
thousands of legitimate diffs could bury genuine errors. Mitigation: rule-engine first
(R2 path), so expected diffs are *predicted*, and only unpredicted diffs enter the
adjudication queue.

## R4 — Tafsīr licensing encumbered · MEDIUM · decision needed before launch

The English abridged Ibn Kathīr (Darussalam, already imported: ~1,895 rows) is
**copyright, all rights reserved** — widely mirrored online, but mirroring ≠ license.
Options: (1) dev/private use now, resolve before public launch; (2) replace with
QUL-hosted tafsīrs that carry explicit open licenses; (3) seek permission. Arabic
classical source texts (Ibn Kathīr's Arabic) are public domain — encumbrance is on the
translation/abridgment layer only.

## R5 — PDF pagination must be proven page-for-page, not assumed · MEDIUM

Our PDF is 604 pages (matches Madani convention) but Khalaf rasm differences can shift
line flow. The pilot (`TEST_CASE.md`) therefore checks, per sampled page, that the PDF
page's ayah range equals `word_layout`'s ayah range for that page number. If mismatches
appear, page-true rendering follows the **PDF**, and a Khalaf-specific page map becomes
part of the delta layer.

## R6 — Encoding-convention drift between sources · LOW

314 āyāt differ from quran.com text purely in encoding: 277 = standalone hamza ء vs
tatweel+hamza-above; 38 = small-yeh U+06E6 vs tatweel; a handful of spacing/small-seen
placements. Not text errors (bucket b-analog for encodings). Pick one convention at R1
migration time; font choice must render the chosen one without tofu (EVALS Phase 0 last item).

## R7 — Audio segment provenance unverified · LOW

Segments are machine-well-formed (audit PASS) but their timing accuracy is unverified by
ear, and provenance is undocumented. Khalaf-specific check in pilot: sūrah-boundary
basmalah handling (Ḥamzah reads consecutive sūrahs without basmalah) and saktah timing.
Spot-check 5 sūrahs during Phase 0.5.

## R8 — Counting scheme · RESOLVED

Kūfī count (6,236) confirmed consistent across text, divisions, and audio (audit-proven).
Khalaf ʿan Ḥamzah is a Kūfan reading using the Kūfī count — text, audio, tafsīr keys all
agree. No off-by-one risk detected.
