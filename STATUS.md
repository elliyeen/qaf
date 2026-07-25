# Qaf — Status Audit
**Date:** 2026-07-05 (supersedes earlier same-day audit below the fold)
**Context:** Digital Mushaf build (see `MISSION.md`). **verify-mushaf full has been
RUN end-to-end for the first time.** Result: below the ≥99.9% gate — expected,
honest, out-of-sample first run. Details below.

---

## verify-mushaf full — RUN COMPLETE (2026-07-05)

All four EVALS.md Phase 0.5 full-run items are done:

1. **604-page PDF→ayah map** — DONE, 6/6 gates PASS (`scripts/build_page_map.py`
   → `data/reference/khalaf-page-map.json`, `reports/page-map/RESULTS.md`).
   16 pages disagree with QPC pagination (expected R5 edition reflow) —
   still has an **unchecked sign-off line** for Abdullah to eyeball the 16
   boundary probe strips.
2. **`derive_khalaf.py` widened to full Qur'an** (114 surahs, 6,236 ayahs,
   uncommitted in working tree) — PASS: 6,236 recitation texts, 6,234 delta
   candidates (2 basmalah, 161 idgham, 1423 imalah, 4641 sakt, 5 vocalization,
   2 ishmam). STATIC farsh list intentionally frozen at the 6 pilot-scope
   entries per its own governance comment — do not add more from memory.
3. **Full-run extractor** — `scripts/pilot/extract.py` now reads
   `data/reference/khalaf-page-map.json` for per-page ayah ranges (replacing
   the old 3-page `PDF_CONTENT` hardcode) and takes optional page numbers as
   CLI args (defaults to all 604). Handles the p499/p500 medallion-split
   anomaly via the page map's flags. **604/604 pages PASS alignment.**
4. **604-page diff run** — `scripts/pilot/diff.py` now auto-discovers pages
   from `extract-summary.json` and writes `reports/pilot/RESULTS-full.md` +
   the ≥99.9% gate check. **Result: 96.78% agreement, gate FAILS.**
   words=77,429, agree=74,936, bucket(a)=2,493, bucket(b)=0, **bucket(c)=0**
   (zero rasm errors — the MISSION.md zero-tolerance gate is clean).
   2,574 adjudication entries in `reports/pilot/diff.json` (`adjudication`
   array) — mostly `hafs_diff` (999, the frozen STATIC farsh gap) and
   `imalah` (967, the pattern rule's word-list/suffix heuristic is too
   narrow at full scale). This is the expected, honest state per memory's
   own calibration caveat: "rules tuned on 3 pilot pages — 604 run is
   out-of-sample." **Do not paper over this by inventing citations** — R2's
   ruling requires every rule to trace to a verifiable Shāṭibiyyah source.
5. **5% visual audit** — 31/604 pages (5.1%), stratified random sample,
   all PASS (line breaks, medallions, furniture, color-boxing all correct
   against the underlying PDF). `reports/pilot/visual-audit-full.md`.

**Bottom line: the pipeline is verified sound (alignment 604/604, zero
rasm errors, visual spot-check clean) but the coloring rule-engine's
coverage is incomplete at full-Qur'an scale.** Closing the 96.78% → 99.9%
gap is a scholarship task (citing more farsh/imalah/sakt rules against a
printed Shāṭibiyyah), not an engineering one — flag for Abdullah + whoever
does the qirāʾāt citation work next.

## Known-good building blocks (unchanged, still valid)

- Medallion detection: matched HQPB2 half-glyph pairs (U+00A7/U+00A8),
  6,236 exact, no digit-decoding needed for the page map. Digit decode
  (`ord(char)-0xA9`) exists as a cross-check if ever needed elsewhere —
  46/47 verified, 1 known font-ligature exception on "11".
- `scripts/pilot/anchor.py` — automated row/word alignment via medallion
  anchors + width-regression DP, zero manual pins, used for all 604 pages.
- R5 (edition reflow within surahs, resyncs at boundaries) confirmed at
  full scale: 16 pages disagree with QPC pagination, all attributable to
  reflow, not defects.

## Remaining before Phase 1 (page-true rendering) can start

1. Abdullah's sign-off on the 16 R5 boundary pages (`reports/page-map/RESULTS.md`).
2. Qirāʾāt scholarship pass to raise rule coverage toward 99.9% — needs a
   citable source (printed Shāṭibiyyah or equivalent), not memory-recall.
3. Once coverage is fixed, re-run `scripts/pilot/diff.py` (no code changes
   needed, it already scopes to all 604 pages) to re-check the gate.
4. Populate `TAJWID_ADJUDICATION.md` with real full-scope adjudication
   entries (currently only has the 3-pilot-page candidates from
   `derive_khalaf.py`'s old PILOT-scope run — needs regenerating from the
   current full-scope `khalaf_deltas` table, or a decision on whether the
   diff.json `adjudication` array is the operative queue instead).

## Known risks carried forward

- R4 (Ibn Kathir tafsir licensing) — audited in commit d4b8b4f, recommendation
  pending Abdullah's review before public launch.
- Two commits' worth of uncommitted work in the tree (`derive_khalaf.py`
  full-scope widening, `TAJWID_ADJUDICATION.md`, this session's extract.py/
  diff.py generalization) — needs a commit before it's at risk of being lost.
