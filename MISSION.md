# MISSION — Project Qaf: Digital Mushaf (Riwāyat Khalaf ʿan Ḥamzah)

**Adopted:** 2026-07-03 · **Standard:** إتقان — correctness of Quranic text, riwāyah rules, and tafsīr attribution outranks every feature.

---

## Destination

A production-grade PWA where a student can, in one app, online or offline:

1. **Read** — true 604-page mushaf layout (book pages, not scrolling text), tajwīd color coding correct for **Khalaf ʿan Ḥamzah** (five-category legend), not Hafs defaults.
2. **Listen** — Abdur-Rashid Sufi (Khalaf) recitation, ayah-by-ayah with synchronized highlighting.
3. **Memorize** — SRS engine (ayah + page granularity), listen-repeat loops, progressive hide, recall tests, progress by sūrah/juzʾ/ḥizb/page.
4. **Understand** — Tafsīr (classical, sourced, attributed — never AI-generated) and a distinct Tadabbur section (reflection prompts, root analysis, cross-refs, private notes).
5. **Learn Arabic** — evidence-based Quranic Arabic track integrated with the mushaf (tap-a-word) and the same SRS engine.

## Failure states (non-negotiable)

- Rendering Hafs text/marks while claiming Khalaf.
- Any rasm error. Zero tolerance — the 0.1% error budget applies to color classification only.
- Unattributed or AI-paraphrased tafsīr presented as scholarship.
- Silent ayah-numbering mismatch between text, audio, and tafsīr.

## Build sequence (strict order, stop for review at each boundary)

- **Phase 0** — Canonical Madani base at 100%: text checksummed, 604-page + juzʾ/ḥizb/rubʿ divisions loaded and verified against ≥2 independent references, character inventory audit, audio completeness audit.
- **Phase 0.5** — Stare-and-compare vs the Khalaf PDF (ground truth, 604 pp): diffs bucketed as (a) coloring disagreement, (b) expected riwāyah divergence, (c) genuine text error (halts). Pre-flight: 3-page pilot per `TEST_CASE.md`, user sign-off before full run.
- **Phase 0.75** — `RISKS.md` review with user. No Phase 1 feature code before sign-off.
- **Phase 1** — Page-true rendering + Khalaf coloring (gate: ≥99.9% word-level color agreement, zero rasm diffs, 5% visual audit).
- **Phase 2** — Ḥifẓ system. **Phase 3** — Tafsīr/Tadabbur. **Phase 4** — Arabic track. **Phase 5** — PWA hardening.

## Ground truth

`data/reference/khalaf-an-hamzah.pdf` — color-coded Khalaf mushaf, 604 pages, image-based, five-color legend. Authoritative for layout and coloring. Verification oracle for the whole pipeline (`verify-mushaf` harness, re-run on every data change).

## Stack

Rust backend (existing `qaf` workspace: quran-db/quran-api/quran-mcp), TypeScript/React frontend (`qaf-web`, Next.js), PWA with service worker + IndexedDB. No new frameworks without stating why the existing choice fails.

## Non-goals (v1)

No other riwāyāt in UI (architecture may anticipate them). No social features. No AI-generated tafsīr. No app-store builds — PWA only.
