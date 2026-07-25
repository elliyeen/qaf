# TEST_CASE.md — Qaf Pre-Flight Pilot: 3-Page Stare-and-Compare

*This is the dry-run specification. It shows exactly what the pilot does and what its results must look like BEFORE the full prompt is executed. Numbers in the results tables are illustrative of the expected shape — real values come from the run. The full 604-page comparison does not start until these results are reviewed and approved.*

---

## SCOPE

Three pages chosen to exercise every diff bucket:

| Page | Content | Why chosen |
|------|---------|------------|
| 1 | Al-Fātiḥah | Smallest page, ornamental frame, known baseline — pipeline smoke test |
| 562 | Start of Al-Mulk | Sūrah header mid-mushaf, tests sūrah→page mapping + header/basmalah handling |
| 582 | Start of Juzʾ 30 (An-Nabaʾ) | Tests juzʾ boundary marker detection + dense short-āyah layout |

## PRE-CONDITIONS (Phase 0 must already pass)

- [ ] Base Uthmani text loaded and checksummed against declared source — 100%
- [ ] Division data loaded: 604-page map, 30 ajzāʾ, 60 aḥzāb, sūrah→page index
- [ ] Division data cross-verified against 2 independent references, zero conflicts
- [ ] Character inventory audit PASS: full codepoint inventory (letters, hamza/alif forms, all ḥarakāt, all Quranic annotation marks) present, matches source inventory, zero unrenderable glyphs
- [ ] Audio completeness audit PASS: 114/114 sūrahs, every āyah mapped and playable, coverage manifest with checksums emitted, mapped total = counting-scheme total
- [ ] Structural queries pass: "what page does Al-Mulk start on" → 562; "what juzʾ is page 582" → 30; "first sūrah of juzʾ 30" → An-Nabaʾ

If any pre-condition fails, the pilot does not run. Fix Phase 0 first.

## PILOT STEPS

1. Rasterize PDF pages 1, 562, 582 at ≥300 DPI.
2. Extract colored regions per page via ΔE (Lab) clustering against the five Khalaf legend colors; record position + color class per region.
3. Segment lines, align known base-text words to page positions (no OCR — word-order alignment against the known per-page text).
4. Produce per-word color classification from the PDF.
5. Diff against our digital tajwīd data layer, word by word.
6. Classify every diff: (a) coloring disagreement, (b) expected riwāyah divergence (with rule citation), (c) genuine text error.
7. Render our digital version of each page; produce side-by-side image pairs for visual audit.
8. Emit the results report below.

## EXPECTED RESULTS — REPORT FORMAT

### Table 1 — Alignment integrity (must be perfect before color diffs mean anything)

| Page | Words in base text | Words aligned to PDF | Alignment rate | Gate |
|------|-------------------|----------------------|----------------|------|
| 1    | ~29               | ~29                  | 100%           | PASS required |
| 562  | ~[N]              | ~[N]                 | 100%           | PASS required |
| 582  | ~[N]              | ~[N]                 | 100%           | PASS required |

Any word that cannot be aligned = pipeline defect, not a data defect. Fix before proceeding.

### Table 2 — Color classification agreement (illustrative shape)

| Page | Words compared | Agree | Bucket (a) disagreements | Bucket (b) riwāyah divergences | Bucket (c) text errors | Agreement % |
|------|---------------|-------|--------------------------|-------------------------------|------------------------|-------------|
| 1    | 29            | 29    | 0                        | 0                             | 0                      | 100%        |
| 562  | [N]           | [N-2] | 2                        | 3 (saktah marks, cited)       | 0                      | ~98.9%*     |
| 582  | [N]           | [N]   | 0                        | 1 (basmalah handling, cited)  | 0                      | 100%        |

\* Pilot pages may fall below 99.9% individually — the gate is the *full-mushaf* aggregate. What matters in the pilot: every disagreement is explained, every divergence is cited, and bucket (c) is **zero**.

### Table 3 — Adjudication queue sample (what a flagged item looks like)

| ID | Page | Line | Word | Our class | PDF class | Bucket | Evidence | Ruling |
|----|------|------|------|-----------|-----------|--------|----------|--------|
| ADJ-001 | 562 | 4 | [word] | idghām | ibānah | (a) | side-by-side crop attached | PENDING — Abdullah |
| ADJ-002 | 562 | 7 | [word] | (no mark) | sakt | (b) | Khalaf saktah rule [citation] | LOGGED as riwāyah delta |

### Table 4 — Visual side-by-side audit

Three image pairs (PDF page vs our rendered page). Checks: line breaks match, sūrah headers positioned correctly, juzʾ marker present on 582, colors visually consistent. Output: PASS / FAIL per page with annotated discrepancies.

## PASS / FAIL GATES FOR THE PILOT

The full 604-page run is approved only if ALL hold:

1. Alignment rate = 100% on all three pages
2. Bucket (c) genuine text errors = 0
3. Every bucket (a) disagreement has a review-queue entry with image evidence
4. Every bucket (b) divergence has a named Khalaf rule citation — no unexplained diffs
5. All three visual audits PASS on line breaks and structural markers
6. Runtime per page is measured and projected: 604-page full run estimate stated

## WHAT FAILURE TEACHES US (expected risk surface for RISKS.md)

- Alignment failures → line-segmentation weakness on ornamental pages → mitigation: manual anchor points for decorated pages
- High bucket (a) on one color class → legend hex drift in scan → mitigation: recalibrate ΔE tolerance per class
- Any bucket (c) → base text source or PDF edition mismatch → **full stop**, re-verify sources before anything else

---

*Approval line: pilot results reviewed and full run authorized by Abdullah — date: ______*
