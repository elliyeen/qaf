# Full-run 5% visual side-by-side audit — RESULTS

Stratified random sample (seed 42), n=31/604 pages (5.1%), covering early/
mid/late mushaf and several surah-boundary pages (7 pages in the sample
carry a surah title+basmalah band: 224, 226, 460, 518, 559, 575, 604).

Method: read `reports/pilot/overlay-N.png` for each sampled page (the PDF
page rendered with green boxes on every aligned plain word and red boxes
on every aligned word carrying a detected color), checking against the
underlying PDF content visible beneath the boxes.

## Checks per page

- Line breaks match the PDF exactly (no truncation, no merged/split rows)
- Ayah-end medallions render and are positioned correctly
- Surah title / ayah-count / basmalah furniture renders correctly where present
- Red (colored) boxes land only on words with visible ink color in the PDF;
  no unboxed colored words, no falsely-boxed plain words
- No stray/duplicate boxes, no gaps in the box sequence

## Sample (pages)

7, 26, 28, 31, 33, 90, 95, 96, 105, 115, 143, 160, 164, 204, 221, 224, 226,
229, 239, 251, 282, 285, 345, 349, 430, 433, 460, 518, 559, 575, 604

## Result

**31/31 PASS.** No line-break errors, no medallion issues, no color-box
mismatches, no furniture rendering errors — including the 604-word-per-page
alignment on page 604 (three short surahs — al-Ikhlās, al-Falaq, al-Nās —
on one page, the densest furniture case in the sample).

This corroborates the 604/604 programmatic alignment PASS (extract.py) and
gives independent visual confirmation that the automated pipeline is not
silently producing plausible-looking-but-wrong output.
