# PDF -> Ayah-Range Map — RESULTS

**Generated:** 2026-07-05 by `scripts/build_page_map.py` · map: `data/reference/khalaf-page-map.json`

## Gates

- PASS — G1_pdf_identity
- PASS — G2_half_glyphs_agree
- PASS — G3_total_and_nonzero
- PASS — G4_split_medallions_pair
- PASS — G5_pinned_landmarks
- PASS — G6_full_coverage

## QPC mismatches — 16 pages (spot-check queue)

Expected under R5 (edition re-flows within surahs; same text, different page breaks). Verify each boundary by reading the medallion numbers in the probe strips.

| PDF page | PDF range | QPC range | evidence |
|---|---|---|---|
| 254 | 13:35–13:43 | 13:35–13:42 | probe-254-bottom.png, probe-255-top.png |
| 255 | 14:1–14:5 | 13:43–14:5 | probe-255-bottom.png, probe-256-top.png |
| 466 | 39:68–39:75 | 39:68–39:74 | probe-466-bottom.png, probe-467-top.png |
| 467 | 40:1–40:7 | 39:75–40:7 | probe-467-bottom.png, probe-468-top.png |
| 533 | 55:41–55:69 | 55:41–55:67 | probe-533-bottom.png, probe-534-top.png |
| 534 | 55:70–56:16 | 55:68–56:16 | probe-534-bottom.png, probe-535-top.png |
| 536 | 56:51–56:75 | 56:51–56:76 | probe-536-bottom.png, probe-537-top.png |
| 537 | 56:76–57:3 | 56:77–57:3 | probe-537-bottom.png, probe-538-top.png |
| 562 | 67:1–67:10 | 67:1–67:12 | probe-562-bottom.png, probe-563-top.png |
| 563 | 67:11–67:26 | 67:13–67:26 | probe-563-bottom.png, probe-564-top.png |
| 578 | 75:20–76:4 | 75:20–76:5 | probe-578-bottom.png, probe-579-top.png |
| 579 | 76:5–76:25 | 76:6–76:25 | probe-579-bottom.png, probe-580-top.png |
| 588 | 83:7–83:36 | 83:7–83:34 | probe-588-bottom.png, probe-589-top.png |
| 589 | 84:1–84:25 | 83:35–84:25 | probe-589-bottom.png, probe-590-top.png |
| 599 | 98:8–100:11 | 98:8–100:9 | probe-599-bottom.png, probe-600-top.png |
| 600 | 101:1–102:8 | 100:10–102:8 | probe-600-bottom.png, probe-601-top.png |

## Split-medallion pages

- p499: ['end_medallion_on_next_page'] (range [45, 1]–[45, 13])
- p500: ['leading_medallion_of_previous_ayah'] (range [45, 14]–[45, 22])

## Sign-off

- [x] Boundary strips reviewed — map approved for the full 604-page verify run. (Abdullah, 2026-07-06: spot-checked 254/255, 562/563, 599/600 — all consistent R5 reflow, no defects.)
