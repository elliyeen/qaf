# R7 — Khalaf Audio Provenance Verification
**Date:** 2026-07-04 · **Audit type:** read-only, machine checks (ffmpeg/ffprobe) — findings only, nothing fixed.
**Recitation:** Abdur-Rashid Sufi, Khalaf ʿan Ḥamzah (mp3quran.net server16) · 114 files, `data/audio/khalaf/`
**Script:** `scripts/verify_audio_khalaf.py` · **Machine data:** `reports/audio-verification.json`

---

## Executive summary

| Check | Result |
|---|---|
| 1. Basmalah lead-ins (surahs 2–114 excl. 9) | 107/112 have one lead-in phrase (basmalah-like) **before** the ayah-1 segment; 3 have no lead-in at all; 2 have a short unclear phrase |
| 2. Hafs sakt sites (18:1, 36:52, 69:28, 75:27, 83:14) | 3 mid-ayah Hafs sites **clean** (no pause ≥150 ms) — strong evidence this is **not** mislabeled Hafs audio. One 378 ms sakt-like pause at the 18:1→2 junction needs ear adjudication |
| 3. Segment boundaries (surahs 1, 18, 36, 67, 78) | 18/36/67/78 **PASS** (contiguous, no overlaps, cuts in low energy). **Surah 1 FLAG** — 4 of 6 ayah-start cuts have speech-level energy in the 150 ms before the cut → probable onset clipping |

**Provenance verdict (machine-level):** consistent with a genuine Khalaf ʿan Ḥamzah recitation. The three mid-ayah saktāt that are unique to Hafs (36:52, 75:27, 83:14) are absent. The remaining ambiguities are listed under "Verify by ear."

---

## Check 1 — Basmalah lead-ins

**Why this check:** Ḥamzah joins consecutive sūrahs **without** basmalah. These are per-sūrah files, so a basmalah at file start is not per-se wrong (the ibtidāʾ ruling at a sūrah's start differs from waṣl between sūrahs) — but it has a product consequence: **if the player stitches sūrahs back-to-back and includes file lead-ins, listeners hear basmalah between sūrahs, contradicting the riwāyah.** Because 107 of the lead-ins sit *before* the ayah-1 segment, a player that starts playback at `audio_segments.start_ms` will skip them automatically. That behavior should become an explicit player requirement.

**Method:** for each sūrah 2–114 (excl. 9), the audio before the ayah-1 segment start was analyzed with ffmpeg `silencedetect` (−40 dB, 300 ms); contiguous speech regions ≥400 ms count as phrases. Machine analysis cannot distinguish basmalah from istiʿādhah by energy alone — phrase *content* is unverified by ear.

**Verdict distribution (112 sūrahs):**

| Verdict | Count | Meaning |
|---|---|---|
| ONE_PHRASE_LIKELY_BASMALAH | 107 | One continuous phrase in the lead-in (median 10.6 s — basmalah alone, or istiʿādhah+basmalah joined) |
| NO_ROOM_FOR_BASMALAH | 3 | Ayah-1 segment starts ≤100 ms into the file — sūrahs **56, 89, 98** |
| SHORT_PHRASE_UNCLEAR | 2 | Single phrase too short for a basmalah — sūrahs **25** (2.35 s), **45** (1.35 s), both starting at 0 ms (possible truncated encode) |

Full 112-row table (surah, lead-in ms, phrase count/durations, verdict, confidence) is in `reports/audio-verification.json` → `check1_basmalah_leadins.results`. Selected rows:

| Sūrah | Lead-in (ms) | Phrases | Verdict | Confidence |
|---|---|---|---|---|
| 2 | 25,500 | 1 | ONE_PHRASE_LIKELY_BASMALAH | medium |
| 25 | 2,350 | 1 (2.35 s, at 0 ms) | SHORT_PHRASE_UNCLEAR | low |
| 45 | 1,350 | 1 (1.35 s, at 0 ms) | SHORT_PHRASE_UNCLEAR | low |
| 56 | 50 | 0 (seg-1 probe: 1 burst, 4.3 s) | NO_ROOM_FOR_BASMALAH | high |
| 89 | 50 | 0 (seg-1 probe: 1 burst, 9.0 s) | NO_ROOM_FOR_BASMALAH | high |
| 98 | 100 | 0 (seg-1 probe: 1 burst, ≥17.8 s) | NO_ROOM_FOR_BASMALAH | high |

**Interpretation of the 3 zero-lead files:** either the basmalah is genuinely absent (fine for Ḥamzah), or it is fused inside the ayah-1 segment (timing-data defect — segment 1 would then start with basmalah, wrong highlighting). The segment-1 energy probe found a single continuous burst in each, so machine analysis cannot separate the two cases. Sūrah 56's burst (4.3 s) is short enough that basmalah is probably absent; 89 (9.0 s for the short ayah والفجر وليال عشر) leans toward basmalah being fused in. Ear check required.

---

## Check 2 — Saktah sites

**Why this check:** the four famous saktāt at 18:1→2 (عوجا ۜ), 36:52 (مرقدنا ۜ هذا), 75:27 (من ۜ راق), 83:14 (بل ۜ ران) — plus the 69:28→29 junction (ماليه ۜ هلك) — are distinctive of **Hafs**; the other canonical readers do not observe them. Ḥamzah's own sakt sites (sākin before hamzah) are different. Presence of these pauses would be a provenance red flag (Hafs audio mislabeled as Khalaf).

**Method:** silence detection (−35 dB, ≥150 ms) inside each ayah segment plus 3 s into the following ayah; pauses touching window edges excluded.

| Site | Expected (Khalaf) | Found | Verdict |
|---|---|---|---|
| 18:1→2 junction | no sakt | **1 pause, 378 ms, at 0:30.004–0:30.382 in `018.mp3`, exactly at the ʿiwajā/qayyimā junction** | **FLAG — ear check** |
| 36:52 mid-ayah | no sakt | none ≥150 ms | PASS |
| 69:28→29 junction | no Hafs-style sakt | none ≥150 ms | PASS |
| 75:27 mid-ayah | no sakt | none ≥150 ms | PASS |
| 83:14 mid-ayah | no sakt | none ≥150 ms | PASS |

**Interpretation:** the three mid-ayah sites are unambiguous — a Hafs reciter *must* pause there, and no pause ≥150 ms exists. This is the strongest machine evidence that the recording is genuinely not Hafs. The 18:1→2 pause is at an **ayah boundary**, where a brief articulation gap can occur naturally when joining; but 378 ms with no breath-length stop is also exactly what a sakt sounds like. It needs a human ear (see below). Note the reciter *joins* 18:1→2 (segments are contiguous, no inter-ayah stop), which is itself unusual relative to his normal pause-between-ayahs style elsewhere in the file.

---

## Check 3 — Segment-boundary sanity (sūrahs 1, 18, 36, 67, 78)

**Method:** for all consecutive segment pairs: contiguity (gap = next.start − prev.end), overlap detection, and cut-energy analysis — mean volume in the 150 ms **after** each ayah-end cut and the 150 ms **before** each ayah-start cut (speech there means the cut clips recitation). Threshold −35 dB; readings within 3 dB of threshold are classed `marginal` (reverb tail / room noise) and do not fail the check.

| Sūrah | Segments | Overlaps | Gap min/med/max (ms) | Likely-speech cuts | Marginal cuts | Verdict |
|---|---|---|---|---|---|---|
| 1 | 7 | 0 | 532 / 720 / 973 | **4** | 1 | **FLAG** |
| 18 | 110 | 0 | 0 / 0 / 0 | 0 | 0 | PASS |
| 36 | 83 | 0 | 0 / 0 / 0 | 0 | 6 | PASS |
| 67 | 30 | 0 | 0 / 0 / 0 | 0 | 0 | PASS |
| 78 | 40 | 0 | 0 / 0 / 0 | 0 | 7 | PASS |

**Sūrah 1 detail** — every flagged cut is an ayah-**start**; energy in the 150 ms before the start point reaches −25 dB (clear speech). The ayah onset appears to begin slightly *before* `start_ms`, i.e., seeking to segment start would clip the first phoneme:

| Boundary | Start cut at | Pre-cut energy |
|---|---|---|
| 1→2 | 0:10.015 | −25.0 dB (likely speech) |
| 2→3 | 0:14.758 | −30.7 dB (likely speech) |
| 3→4 | 0:18.750 | −34.8 dB (marginal) |
| 4→5 | 0:22.806 | −28.9 dB (likely speech) |
| 5→6 | 0:28.209 | −30.8 dB (likely speech) |

Sūrah 1's segments also differ structurally from every other sampled sūrah (gapped ~700 ms vs. exactly contiguous), consistent with a different provenance — `data/audio/khalaf/seed_001.sql` suggests sūrah 1 timings were hand-seeded rather than produced by the same pipeline. **Finding only — no fix applied.** If confirmed by ear, the fix (other session / later phase) is to re-derive sūrah 1 segments or shift starts earlier by ~150–250 ms.

**Side observation:** the "117 files" in `STATUS.md` §4 are 114 MP3s + `ingest.py`, `seed_001.sql`, `__pycache__` — there are no extra/unidentified audio files.

---

## Items for Abdullah to verify by ear

Priority order; file paths relative to `data/audio/khalaf/`.

1. **`018.mp3` @ 0:29.5–0:31.0** — is the 378 ms gap at عوجا → قيما a sakt (Hafs signature; would question provenance) or a natural articulation gap while joining the ayahs? This is the single most important listen in the audit.
2. **`001.mp3` @ 0:10.0, 0:14.75, 0:22.8, 0:28.2** — seek to each position (segment starts): is the first letter of الحمد / الرحمن / إياك / اهدنا clipped? If yes, sūrah 1's hand-seeded timings need re-derivation.
3. **`056.mp3`, `089.mp3`, `098.mp3` @ 0:00** — does the file begin directly with ayah 1 (fine), or with a basmalah fused into the ayah-1 segment (timing defect, wrong highlighting)?
4. **`025.mp3`, `045.mp3` @ 0:00** — the 1.3–2.4 s phrase before ayah 1: a truncated basmalah (damaged encode) or something benign?
5. **Any 2–3 sūrahs, spot-check Khalaf-positive markers** (machine can't do this): sakt on sākin before hamzah (e.g., مِنْ ءَامَنَ patterns), imālah sites, and the ḥadhf/tashīl behaviors distinctive of Ḥamzah — to positively confirm the riwāyah rather than merely rule out Hafs.
6. **Product decision (no listening needed):** confirm the player must always start playback at `audio_segments.start_ms` (never file offset 0) when auto-advancing between sūrahs, so file lead-in basmalahs are never heard at sūrah junctions — this keeps playback faithful to Ḥamzah's no-basmalah junction practice.

## Parameters / reproducibility

Silence thresholds: lead-ins −40 dB / 300 ms min-silence / 400 ms min-phrase; sakt sites −35 dB / 150 ms; cut windows 150 ms at −35 dB (marginal band to −32 dB). Re-run: `python3 scripts/verify_audio_khalaf.py` (read-only; ~4 min).
