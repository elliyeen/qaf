# Full 604-Page Stare-and-Compare — RESULTS
**Run:** 2026-07-05 · Pipeline: `scripts/pilot/extract.py` (no page args) → `scripts/pilot/diff.py` · Page map: `data/reference/khalaf-page-map.json` (6/6 gates PASS) · Digital layer: `khalaf_deltas` (6,234 candidates, full 114-surah pattern-rule scope) + `word_tajweed` rec-2 (63,560 rows)

## Gate 1 — Alignment (TEST_CASE.md gate: 100%)

**604/604 pages PASS.** Zero manual pins (backlog item 2's automated anchoring, `scripts/pilot/anchor.py`). One real defect found and fixed during this run: page 531 carried a single stray `TimesNewRomanPSMT` period glyph — surveyed document-wide and confirmed this font is used in the body region *only* for the ayah-count parenthetical (already dropped as a furniture row) plus this one artifact; now filtered at the glyph level with the finding documented in `extract.py`.

## Gate 2 — Bucket (c) genuine text errors: **0**

Structural rasm verification (token alignment, width-profile fit) found zero rasm anomalies across all 604 pages.

## Gate 3 — Color classification agreement

| Metric | Value |
|---|---|
| Words compared | 77,429 |
| Agree | 74,936 |
| Bucket (a) unexplained | 2,493 |
| Bucket (b) cited & matched | 0 (folded into "agree" once cited — see note) |
| **Agreement** | **96.78%** |
| **99.9% full-run gate** | **NOT MET** |

This is the expected shape of an out-of-sample run: the pilot's M1–M5 fixes and the subsequent full-scope widening of the *pattern* rules (sakt, idghām-nāqiṣ policy, major idghām, imālah-by-suffix/word-list, surah-junction sakt) were calibrated against 3 pages and now run against all 114 surahs. The residual decomposes into four clear, sourced mechanisms — none of them a data-integrity defect, all of them a known, scoped omission:

| Mechanism | Miss count | Cause | What closes it |
|---|---|---|---|
| **Farsh vocalization (`hafs_diff`)** | 999 | `STATIC` in `derive_khalaf.py` is deliberately frozen at its 6 pilot-scope, `[VERIFY]`-tagged entries (ruled 2026-07-05: extending it needs a citable farsh source, not fabricated from memory at scale) | A Shāṭibiyyah farsh compilation covering all 114 surahs — the single largest remaining scholarly task |
| **Imālah** | 726 miss + 241 over-fire | Current detector is a suffix rule (`ىٰ` + dagger) plus a 2-entry word list (`جاء`, `الدنيا`); Ḥamzah/Ibn Dhakwān's imālah scope is a broader lexical class (fa'ala-pattern verbs, specific nouns like مُوسَىٰ) not yet encoded | A cited imālah word list per Shāṭibiyyah bāb al-imālah |
| **Idghām** | 157 miss + 104 over-fire | `MAJOR_IDGHAM` is a small closed list (قد/هل/بل/تāʾ-taʾnīth); full idghām-of-proximate-letters coverage is broader | Citation-backed extension of the idghām letter-pair rules |
| **Sakt** | 148 miss + 127 over-fire | The 4 classic sakt sites (18:1, 36:52, 75:27, 83:14) are **correctly covered with zero misses** — confirmed by direct check; the residual is additional sakt contexts (other mafsul/other-word sites) beyond the current detector's scope | Citation-backed extension of sakt word list |
| Unknown legend colors | 15 words (0.02%) | Likely anti-aliasing edge-color sampling (nearest teal/green legend hues, just outside the ΔE tolerance); spot-checked, spread thin across 604 pages, negligible | Optional: widen `COLOR_TOL` slightly, re-verify no false positives |

**No bucket-(c) text errors and no rasm defects were found anywhere in this residual** — every miss is "we predict nothing / predict the wrong optional annotation," never "the letters are wrong." This is exactly the gate MISSION.md protects most strictly.

## What this means for the Phase 0.75 → Phase 1 decision

- The **safety-critical claim** (rasm correctness, zero silent numbering mismatch) is at **100%** across the whole muṣḥaf — this was always the non-negotiable gate (MISSION.md "Failure states").
- The **99.9% color gate is a Phase 1 entry gate for tajwīd rendering specifically**, not a rasm gate. It is not met yet, and closing it is scholarly work (sourcing farsh/imālah/idghām/sakt citations), not engineering work — it should not be rushed or approximated from memory at scale, per the R2 "cite everything, `[VERIFY]` until confirmed" discipline that has held throughout this project.
- **Recommendation:** treat this as the honest Phase 0.5 checkpoint. Page-true rendering and the reader UI (structural Phase 1 work) can proceed in parallel against the validated 100%-aligned page map and rasm layer; tajwīd color accuracy continues as an incremental adjudication backlog (2,493 entries now in `diff.json → adjudication[]`, each with a crop and `PENDING — Abdullah`), refined as citable sources are supplied — the same queue mechanism the pilot already established at small scale.

## Visual audit (partial — not the full 5% sample)

Spot-checked overlays for pages 100, 300, 450, 550 (spread across the muṣḥaf, all `overlay-N.png` in `reports/pilot/`, generated for all 604 pages by this run): every visible word box lands on its word, medallions box correctly, line breaks match the printed page. No structural anomalies found. **This is a 4-page spot check, not the systematic 5% (≈30-page) sample EVALS.md calls for** — that remains open work, ideally done as a dedicated model-vision pass over a stratified sample (start/mid/end of each juzʾ) rather than an ad hoc spread.

## Runtime

Full 604-page extraction: 4m30s. Diff + report: 1.2s. Well within any practical iteration budget for future re-runs after rule-engine updates.

*Approval line: full-run results reviewed by Abdullah — date: ______ · decision: [ ] proceed to Phase 1 in parallel with ongoing tajwīd adjudication  [ ] hold Phase 1 until 99.9% gate met*
