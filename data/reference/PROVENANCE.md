# Mushaf Source Provenance

## khalaf-an-hamzah.pdf

| Field | Value |
|-------|-------|
| File | `data/reference/khalaf-an-hamzah.pdf` (canonical ground-truth path per MISSION.md) |
| SHA-256 | `a3f274188ea74f324f741584389460beed25996f0fdb091efad26fc73146d0a8` |
| Size | 7,025,060 bytes |
| Pages | **604** (matches standard Madani mushaf pagination) |
| Riwāyah | Khalaf ʿan Hamzah (خلف بن هشام البزار عن حمزة بن حبيب الزيات) — one of the two riwāyāt of the qirāʾah of Hamzah, from the ten canonical qirāʾāt |
| Embedded title | `Microsoft Word - القرآن الكريم برواية خلف عن حمزة.doc` (decoded from Windows-1256 hex) |
| Producer | PScript5.dll Version 5.2 (PostScript → PDF conversion of a Word document) |
| Acquired | 2026-06-14 (file mtime), committed 2026-07-03 |
| Acquired by | Abdullah (`/Users/yaqeen/Downloads/khalaf-an-hamzah.pdf`) |
| Publisher imprint | **www.islamweb.net** — printed in the page footer (visible in the extracted text layer of pages 1 and 562) |
| Original source URL | [VERIFY: exact islamweb.net download URL / edition — needed before full 604-page run] |
| Text layer | Present but in a legacy non-Unicode font encoding (pre-Unicode Arabic Word document); NOT usable as machine-readable text without a custom glyph→Unicode cmap. Treat the PDF as image-based ground truth (rasterize + ΔE), per TEST_CASE.md. |
| Tajwīd color legend | [VERIFY: extract the five Khalaf legend colors from the PDF legend page during pilot step 2] |

## Integrity check

```bash
shasum -a 256 -c <<< "a3f274188ea74f324f741584389460beed25996f0fdb091efad26fc73146d0a8  data/reference/khalaf-an-hamzah.pdf"
```

Any pipeline consuming this PDF (rasterization, ΔE extraction, alignment) MUST verify
the checksum first. A checksum mismatch is a **full stop** per TEST_CASE.md —
re-verify sources before anything else.
