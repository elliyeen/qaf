# Pilot Results — 3-Page Stare-and-Compare (TEST_CASE.md)

> **v2 addendum (2026-07-04, post sign-off):** the M1–M5 fixes ruled by
> Abdullah are implemented (iẓhār-muṭlaq fix in `seed_tajweed.rs`; migration
> 0014 `idgham` kind; imālah lexicon + cross-ayah/junction sakt + major
> idghāms incl. tāʾ-al-taʾnīth in `derive_khalaf.py`; edition-policy nāqiṣ
> pair marks; `diff.py` expectation sources). Re-run:
> **100 % agreement on all three pages, 0 adjudication entries** —
> 38 cited delta candidates, 260 rec-2 word marks, workspace 154 tests green.
> Two oracle-adjudicated khulf choices are encoded with [VERIFY] flags:
> junction sakt not marked after al-Fātiḥah; tāʾ-idghām letter set.
> Caveat recorded: rules were calibrated against these three pages — the
> 604-page run is the out-of-sample test.
**Run:** 2026-07-04 · **Pipeline:** `scripts/pilot/extract.py` → `scripts/pilot/diff.py` · **Ground truth:** `data/reference/khalaf-an-hamzah.pdf` (islamweb, typeset) · **Digital layer:** `khalaf_deltas` (27 cited candidates) + `word_tajweed` (span-derived idghām)

## Method note (deviation from TEST_CASE.md §PILOT STEPS 1–2)
The PDF is **typeset, not scanned**: its vector text layer carries exact glyph
geometry and fill colors. Extraction reads that layer directly — strictly more
precise than the planned 300-DPI raster + ΔE clustering, which remains the
fallback for scanned editions. Glyph encoding is legacy/non-Unicode, so no OCR
is possible or used: words are identified purely by geometry and reading order
and aligned against `word_layout`, as the spec prescribes.

The five legend classes, pinned from the footer legend dots (every page):

| Class | Hex | Label |
|---|---|---|
| hafs_diff | `#B9529F` | الكلمة المخالفة لحفص |
| idgham | `#3953A4` | الإدغام |
| **imalah** | `#ED2024` | **الإمالة** — previously misread as الإبانة; corrected at 600 DPI (`legend-zoom.png`) |
| sakt | `#33C6F4` | السكت |
| ishmam | `#F26722` | إشمام الصاد صوت الزاي |

## Table 1 — Alignment integrity (gate: 100 %)

| Page | Tokens expected | PDF boxes | Alignment | Ayah-range check (R5) |
|---|---|---|---|---|
| 1 | 36 (29 w + 7 ۝) | 36 | **100 % PASS** | PASS — 1:1–7 = QPC p1 |
| 562 | 127 (117 w + 10 ۝) | 127 | **100 % PASS** | **FAIL — PDF p562 = 67:1–10; QPC p562 = 67:1–12** |
| 582 | 135 (105 w + 30 ۝) | 135 | **100 % PASS** | PASS — 78:1–30 = QPC p582 |

**R5 realized.** The islamweb edition re-flows text inside surahs (its p562
ends at ۝١٠; 67:11–26 open its p563 — evidence `probe-pdf561/562.png`) and
re-syncs at surah/juzʾ boundaries. Consequence: **a Khalaf page map (PDF page
→ ayah range) is a required Phase 1 deliverable**; page-true rendering follows
the PDF, exactly as RISKS.md R5 planned. Word alignment above is measured
against the PDF's actual content range.

Alignment method: fragment/space segmentation → containment merge (ayah
digits inside ۝) → zero-width mark attachment (hovering waqf signs) →
per-row residual resolution against **visually verified row-token anchors**
(`ROW_TOKENS`, evidence `row-{page}-{row}.png`) — the manual-anchor
mitigation TEST_CASE.md prescribes for decorated/re-flowed pages. One
residual tie (562 row 9, uniform 3.26–3.40 pt justified gaps) was adjudicated
by color-anchor + width-profile proof (`FORCED_MERGES`, crops
`tie562r9-*.png`). Zero unknown colors anywhere.

## Table 2 — Color classification agreement

Word-level, per word class-set (medallion colors folded into the following
word — they arise only from cross-ayah idghām pairs whose receiving glyph
clusters into the ۝ box).

| Page | Words | Plain agree | (b) cited divergences matched | (a) unexplained at run time | (c) text errors | Agreement |
|---|---|---|---|---|---|---|
| 1 | 29 | 24 | **5/5 colored words matched, all cited** | 0 | 0 | **100 %** |
| 562 | 117 | 89 | 13 | 15 words (17 class-diffs) | 0 | 87.2 % |
| 582 | 105 | 58 | 10 | 37 words (39 class-diffs) | 0 | 64.8 % |
| **Total** | **251** | **171** | **28** | **52 words / 56 class-diffs** | **0** | **79.3 %** |

Pilot pages may fall below the 99.9 % full-run gate (TEST_CASE.md note) —
what matters is that **every disagreement is explained and bucket (c) is
zero**. Both hold. All 56 class-level diffs decompose into **five mechanisms**:

| # | Mechanism | Count | Bucket proposal | Fix |
|---|---|---|---|---|
| M1 | **Idghām pair-marking policy**: the edition colors *both* giver and receiver, and colors *only* idghāms the script does not already show with a shadda — idghām nāqiṣ (into و/ي) and every cross-ayah/cross-waqf pair. Our span layer marks within-ayah givers only. | 41 of the 45 `idgham: PDF-yes/ours-no` | (a) → rule-engine upgrade | derive receiver-side + cross-ayah idghām; encode the shadda-visibility policy |
| M2 | **Ḥamzah-specific major idghāms** absent from the Hafs span layer: هَلْ تَرَىٰ (67:3), قَدْ جَآءَنَا (67:9), وَلَقَدْ زَيَّنَّا (67:5), وَكَذَّبُوا۟ … كِذَّابًا region (78:28) | 4 | (b) once cited | add to `khalaf_deltas` — **needs new kind `idgham` (schema gap)** |
| M3 | **Idghām kāmil false positives**: we color طِبَاقًا ۖ مَّا, رُجُومًا لِّـ, فَلَن نَّزِيدَكُمْ — the edition doesn't, because the shadda already shows them | 3 of the 4 `idgham: ours-yes/PDF-no` | (a) policy, no data change | same policy encoding as M1 |
| M4 | **ٱلدُّنْيَا span-layer bug**: نْ+ي inside one word is iẓhār muṭlaq (الدنيا بنيان صنوان قنوان); our Hafs span layer wrongly derived idghām. **A real defect caught by the oracle.** | 1 | (a) — fix `tajweed_spans` deriver | correct the rule engine |
| M5 | **Delta-engine coverage gaps**: imālah lexicon misses ٱلدُّنْيَا, جَآءَنَا; sakt generator misses the tanwīn-before-hamza class (أَلْفَافًا، سَرَابًا، شَرَابًا، وِفَاقًا، عَذَابًا receivers/givers) | 2 + 5 | (b) once cited | extend `derive_khalaf.py` word lists |

Full machine-readable queue: `diff.json → adjudication[]` (56 rows, each with
word key, class, direction, crop path, citation, `PENDING — Abdullah`).

## Table 3 — Adjudication queue sample

| ID | Page | Word | Our class | PDF class | Bucket | Evidence | Ruling |
|---|---|---|---|---|---|---|---|
| ADJ-004 | 562 | 67:3:15 هَلْ | (none) | idgham | M2 → (b) after citing | crops/562-67-3-15.png | PENDING — Abdullah |
| ADJ-010 | 562 | 67:5:4 ٱلدُّنْيَا | idgham | imalah | M4 + M5 | crops/562-67-5-4.png | PENDING — Abdullah |
| ADJ-001 | 562 | 67:2:9 وَهُوَ | (none) | idgham | M1 → (a) engine | crops/562-67-2-9.png | PENDING — Abdullah |
| ADJ-034 | 582 | 78:16:2 أَلْفَافًا | (none) | sakt | M5 → (b) after citing | crops/582-78-16-2.png | PENDING — Abdullah |
| ADJ-021 | 562 | 67:9:4 جَآءَنَا | idgham (قد pair) | imalah + idgham | M2+M5 | crops/562-67-9-4.png | PENDING — Abdullah |

**Basmalah deltas (page scope):** the PDF *prints* the basmalah at the heads
of 67 and 78 (with headers) — Ḥamzah's junction-without-basmalah is
recitation practice, not orthography. The two cited `khalaf_deltas` basmalah
rows stay as **recitation-layer** deltas; no color mark exists or is expected.

## Table 4 — Visual audit

Overlays: `overlay-{1,562,582}.png` (green = aligned box, red = colored word).

| Check | Page 1 | 562 | 582 |
|---|---|---|---|
| Word boxes match visual words | PASS | PASS | PASS |
| Line flow | PASS (matches QPC 7-line Fātiḥah content across 5 typeset rows) | follows PDF's own 9-row flow — **not QPC 13-line** (R5) | follows PDF's own 11-row flow (R5) |
| Surah header + count correct | PASS (٧) | PASS (٣٠) | PASS (٤٠) |
| Juzʾ-30 marker on 582 | — | — | **absent — this edition prints no marginal juzʾ markers** (structural finding, not an error) |
| Colors visually consistent with legend | PASS | PASS | PASS |

## Runtime & 604-page projection

| Step | Per page | Full 604 pages |
|---|---|---|
| Extraction + classification | ≈ 0.45 s | ≈ 4.5 min compute |
| Diff + report | ≈ 0.1 s | ≈ 1 min |

**The compute is trivial; the bottleneck is the two manual layers the pilot
exposed:** (1) the PDF page map (R5) — needs building once, semi-automated by
medallion counting per page + spot verification; (2) row-token anchors —
pilot needed manual pinning on all 3 pages; the full run needs the automated
version (width-model DP + color/medallion anchors + ambiguity flagging with
manual queue for flagged rows only). Estimated one focused session to build
both, then the full run is hours, not days.

## Pilot gates (TEST_CASE.md)

1. Alignment 100 % on all three pages — **PASS**
2. Bucket (c) = 0 — **PASS** (caveat: rasm is verified structurally — token
   count, width profile, medallion positions — not glyph-by-glyph; the
   legacy encoding makes true rasm comparison a Phase 1 visual-audit task)
3. Every (a) has a queue entry with image evidence — **PASS** (56 entries)
4. Every (b) divergence citation — **PASS with [VERIFY] flags**: all 28
   matched divergences carry Shāṭibiyyah citations pending line-number
   verification against a printed edition
5. Visual audits — **PASS** (juzʾ-marker absence recorded as edition trait)
6. Runtime measured + projected — **PASS** (above)

*Approval line: pilot results reviewed and full run authorized by Abdullah — date: **2026-07-04**, path ruled: **fix M1–M5 engine gaps first, then the full 604-page run** (schema change for M2 approved).*
