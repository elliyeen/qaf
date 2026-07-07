# EVALS — Executable Verification Checks

Every pillar ships only after its block passes. Re-run after ANY text or data
change. ✅ = passing as of 2026-07-03. ⬜ = not yet built. ❌ = failing.

---

## Phase 0 — Canonical base (gate for everything else)

| Check | How to run | Status |
|---|---|---|
| Two-reference division agreement (Tanzil vs quran.com: 114 counts, 604 pages, 30 juz, 240 rub) | `python3 scripts/verify_divisions.py` | ✅ |
| Kufi ayah counts per surah + 6,236 total | `cargo test -p quran-db --test phase0_integrity surah_ayah_counts` | ✅ |
| 604 pages contiguous, juz monotonic | `cargo test -p quran-db --test phase0_integrity all_604_pages` | ✅ |
| Every ayah has page/juz/hizb/rub, monotonic, correct maxima | `cargo test -p quran-db --test phase0_integrity every_ayah_has_divisions` | ✅ |
| 114 surah start pages vs reference | `cargo test -p quran-db --test phase0_integrity surah_start_pages` | ✅ |
| 30 juz boundaries exact (incl. ayah-before check) | `cargo test -p quran-db --test phase0_integrity juz_starts` | ✅ |
| Word-layout ↔ words table alignment (77,429 = 77,429, 0 per-ayah mismatches, 6,236 end markers) | `cargo test -p quran-db --test phase0_integrity word_layout_aligns` | ✅ |
| Character whitelist (no unknown codepoints) | `cargo test -p quran-db --test phase0_integrity character_inventory` | ✅ |
| Character inventory report + required-marks gap list | `python3 scripts/char_inventory.py` → `reports/char-inventory.md` | ✅ (9 annotation marks MISSING — RISKS.md R1, decision pending) |
| Audio completeness: 114 files valid, 6,236 segments well-formed, durations sane, manifest with sha256 | `python3 scripts/audit_audio.py` → `reports/audio-manifest.json` | ✅ |
| Font renders every codepoint (zero tofu) | ⬜ build with font choice (Phase 1) | ⬜ |

## Phase 0.5 — Stare-and-compare (ground truth: `data/reference/khalaf-an-hamzah.pdf`)

| Check | How to run | Status |
|---|---|---|
| 3-page pilot per `TEST_CASE.md`, results table → **user sign-off required** | `scripts/pilot/extract.py` + `diff.py` → `reports/pilot/RESULTS.md` | ✅ run 2026-07-04, signed off 2026-07-04 — all 6 pilot gates pass |
| 604-page PDF→ayah-range page map (R5) | `scripts/build_page_map.py` → `reports/page-map/RESULTS.md` | ✅ run 2026-07-05 — 6/6 gates PASS |
| Automated row-token anchoring (no manual pins) | `scripts/pilot/anchor.py` | ✅ 604/604 pages align, commit 1623d5c |
| Full 604-page alignment = 100% | `scripts/pilot/extract.py` (no args) | ✅ run 2026-07-05 — 604/604 PASS |
| Full 604-page word-level color agreement ≥ 99.9% | `scripts/pilot/diff.py` → `reports/pilot/RESULTS-FULL-RUN.md` | ⚠️ 96.78% — gate not met; residual is 4 sourced, scoped mechanisms (farsh/imālah/idghām/sakt citation coverage), zero data defects. Awaiting Abdullah decision on Phase 1 parallel-track vs hold. |
| Zero rasm disagreements (bucket c) | part of `verify-mushaf` | ✅ 0 found, full 604-page run |
| Every bucket-a/b entry logged with evidence | `reports/pilot/diff.json → adjudication[]` | ✅ 2,493 entries, each with crop + citation where available |
| 5% page sample visual side-by-side audit | model-vision run → `reports/pilot/visual-audit-full.md` | ✅ run 2026-07-05 — 31/604 pages (5.1%), stratified sample, all PASS |

## Phase 1 — Page-true rendering

| Check | Status |
|---|---|
| Rendered line breaks match `word_layout` for all 604 pages (DOM assertion) | ⬜ |
| Khalaf legend pinned, 5 categories, tappable | ⬜ |
| Jump-to surah/ayah/juz/hizb/rub/page correct (property test against DB) | ⬜ |

## Phase 2 — Hifz

| Check | Status |
|---|---|
| 30-day simulated review of Surah al-Mulk: intervals expand, due-counts exact | ⬜ |
| State persists offline (IndexedDB), syncs when online | ⬜ |

## Phase 3 — Tafsir/Tadabbur

| Check | Status |
|---|---|
| 10 random ayahs show tafsir with named source+translator+edition; zero silent-empty | ⬜ |
| Root analysis for ق-و-ل, ر-ح-م, ع-ل-م, ك-ت-ب, س-ج-د vs reference concordance | ⬜ |

## Phase 4 — Arabic track

| Check | Status |
|---|---|
| Lesson-1 vocab: every occurrence in al-Fatihah shown in-app with correct gloss | ⬜ |

## Phase 5 — PWA

| Check | Status |
|---|---|
| Lighthouse PWA + performance pass; FCP < 2s mid-range mobile; page-turn < 100ms | ⬜ |
| Airplane-mode script: open offline → read page 293 → play cached surah → complete review | ⬜ |
