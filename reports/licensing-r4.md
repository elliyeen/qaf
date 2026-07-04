# R4 — English Tafsīr Licensing Research
**Date:** 2026-07-04 · **Scope:** research + recommendation only — nothing imported, database untouched.
**Context:** `RISKS.md` R4. Current import: English abridged Ibn Kathīr (Darussalam) — 1,895 rows in `reflections` (verified read-only 2026-07-04). Darussalam holds copyright on the English abridgment; wide online mirroring ≠ license. A launch decision is required.

---

## Candidate table

| # | Work | Author / publisher | License status | Evidence | Coverage | Fit with MISSION ("classical, sourced, attributed") | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | **Tafsir Ibn Kathir, English abridged** (current import) | Abridged by Safiur-Rahman al-Mubarakpuri team; © Darussalam | **Copyright, all rights reserved.** No open license found; mirrors (qtafsir etc.) carry no grant | Darussalam retail editions assert full copyright; no license statement on any mirror | Partial in our DB (1,895 ayah-keyed rows) | Excellent — classical source, named abridger | **Do not ship publicly. Keep dev-only, or seek permission** |
| 2 | **English Al-Mukhtasar fī Tafsīr** ("Abridged Explanation of the Quran") | Tafsir Center for Quranic Studies (Riyadh); English tr. credited to Waleed Bleyhesh al-Omary on QuranEnc | **Redistributable with conditions** via QuranEnc: no modification, attribute publisher + QuranEnc.com, cite version number, keep transcript info | QuranEnc About/terms (quranenc.com/en/home/about); hosted at quranenc.com/en/browse/english_mokhtasar; also on QUL (resource 266) | **Full Quran** (all sūrahs, ayah-by-ayah) | Good — contemporary but scholarly, produced under an academic tafsīr center; not a classical text itself but methodologically sourced | **Recommended launch replacement** |
| 3 | **Tafsir al-Jalālayn, English** (Feras Hamza tr.) | Royal Aal al-Bayt Institute (Amman) / Fons Vitae; on altafsir.com and QUL | **Copyright — explicit**: "may not be reproduced… without the prior permission in writing of the Great Tafsirs Project, Royal Aal al-Bayt Institute" | Copyright page of altafsir.com/Books/Al_Jalalain_Eng.pdf | Full Quran | **Excellent — genuinely classical** (al-Maḥallī & al-Suyūṭī), scholarly translation | **Seek permission** — non-profit institute, plausibly grantable for a free app |
| 4 | **Tazkirul Quran** (Wahiduddin Khan, English tr. Farida Khanam) | Goodword Books / CPS International; on QUL (resource 42) | **Reported copyright-free** (Goodword/CPS distribute freely; Internet Archive copies marked so) — but no formal license text located on cpsglobal.org | Goodword/CPS free-distribution pages; secondary statements of copyright-free status; **evidence soft — needs written confirmation** | Full Quran | Weak — a contemporary personal commentary with a modernist orientation, not classical sourced scholarship | **License likely OK, content fit poor — do not adopt as primary** |
| 5 | **Maʿārif al-Qurʾān, English** (Muftī Muḥammad Shafīʿ; tr. supervised by Taqī ʿUthmānī) | Maktaba Darul-Uloom Karachi (authorized English ed. 2005); on QUL (resource 34) | **Copyright; no explicit open license found.** Publisher tolerates/enables free PDF circulation but no written redistribution grant located | Authorized-edition imprint; free PDFs widely hosted incl. archive.org; no license page found | Full Quran (8 vols) | Good — Deobandī classical-methodology commentary, fully attributed | **Seek permission** (publisher historically amenable to daʿwah distribution) |
| 6 | **Arabic classical tafsīr texts** (Ibn Kathīr, al-Ṭabarī, etc.) | Public-domain classical authors | **Public domain** (encumbrance in R4 is only on the English translation/abridgment layer) | Author death dates; RISKS.md R4 already notes this | Full | Excellent (Arabic-reading users only) | **Unencumbered — can ship any time** |

Notes on evidence quality:
- **QuranEnc terms** (candidate 2) are the clearest written grant found: redistribution permitted with (i) no modification/addition/deletion, (ii) attribution to publisher and QuranEnc.com, (iii) version number cited on re-publication, (iv) transcript info retained, plus soft asks (report errata, track updated versions, no inappropriate ads alongside). All conditions are compatible with Qaf's free PWA and its attribution-first tafsīr UI.
- A caveat on candidate 2: the Tafsir Center's own site (mokhtasr.com) T&C state personal, non-commercial use only. The QuranEnc distribution carries its own broader grant — QuranEnc is the channel to rely on (download from QuranEnc, attribute QuranEnc + version). If maximum rigor is wanted, one email to the Tafsir Center resolves the discrepancy.
- **QUL hosts candidates 2–5 but publishes no per-resource license metadata** (checked 2026-07-04); QUL's FAQ says copyright varies per resource and users must verify with the original author. QUL availability therefore proves nothing about licensing — always trace to the original publisher.

---

## Recommendation

1. **For launch:** replace the Darussalam Ibn Kathīr rows with **English Al-Mukhtasar sourced from QuranEnc** (not from QUL, so the version-number and transcript conditions can be honored). It is the only full-coverage English tafsīr found with an explicit written redistribution grant. Store publisher, QuranEnc source URL, and version number in `reflections.source` per the attribution requirement — this also satisfies MISSION's attribution mandate and the Phase 3 eval ("named source+translator+edition").
2. **In parallel (restores a classical English tafsīr):** send permission requests for **Jalālayn/Hamza** (Royal Aal al-Bayt Great Tafsirs Project) and/or **Darussalam Ibn Kathīr**. Both are strong classical fits; either grant would upgrade the tafsīr pillar. Maʿārif al-Qurʾān is a third permission target if a longer commentary is wanted.
3. **Until replacement lands:** current Ibn Kathīr rows are fine for private dev (RISKS.md R4 option 1) but must be flagged **not-for-launch**; add "reflections table contains only license-cleared rows" to the Phase 3 / launch gate.
4. **Arabic layer:** classical Arabic tafsīr texts are public domain and can be planned for Phase 3 without any licensing dependency.

**Decision needed from Abdullah:** approve (1) as the launch path — i.e., English Al-Mukhtasar becomes the default English tafsīr — and decide whether to send the two permission emails in (2) now or after the pilot.
