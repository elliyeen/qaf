#!/usr/bin/env python3
"""Phase 0 character inventory audit — emits reports/char-inventory.md.

Enumerates every codepoint in ayahs.text_uthmani, names it, counts it, and
classifies it. The hard whitelist gate lives in
crates/quran-db/tests/phase0_integrity.rs (character_inventory_within_whitelist);
this script produces the human-readable report and flags the known gaps.
"""
import sqlite3, unicodedata, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
db = sqlite3.connect(ROOT / "qaf.db")

freq = collections.Counter()
for (t,) in db.execute("SELECT text_uthmani FROM ayahs"):
    freq.update(t)

CATEGORIES = [
    ("Base letters", lambda c: "ARABIC LETTER" in unicodedata.name(c, "") and ord(c) < 0x0670),
    ("Alif variants / superscript", lambda c: ord(c) in (0x0670, 0x0671)),
    ("Harakat & tanwin", lambda c: 0x064B <= ord(c) <= 0x0652),
    ("Combining (maddah/hamza)", lambda c: ord(c) in (0x0653, 0x0654, 0x0655)),
    ("Quranic annotation marks", lambda c: 0x06D6 <= ord(c) <= 0x06ED),
    ("Other", lambda c: True),
]

# Marks required by the mission spec that a full Madani text carries.
REQUIRED_ANNOTATIONS = {
    0x06D6: "waqf ۖ (sala)", 0x06D7: "waqf ۗ (qala)", 0x06D8: "waqf ۘ (meem)",
    0x06D9: "waqf ۙ (la)", 0x06DA: "waqf ۚ (jeem)", 0x06DB: "waqf ۛ (three dots)",
    0x06DD: "end of ayah ۝", 0x06DE: "rub el hizb ۞", 0x06E9: "sajdah ۩",
}

lines = ["# Character Inventory — Base Text (`ayahs.text_uthmani`)",
         "", f"Distinct codepoints: **{len(freq)}** · Total chars: {sum(freq.values()):,}", ""]
used = set()
for cat, pred in CATEGORIES:
    rows = [c for c in sorted(freq) if c not in used and pred(c)]
    if not rows:
        continue
    used.update(rows)
    lines += [f"## {cat}", "", "| Codepoint | Char | Count | Name |", "|---|---|---|---|"]
    for c in sorted(rows, key=lambda c: -freq[c]):
        disp = c if not unicodedata.combining(c) else f"◌{c}"
        lines.append(f"| U+{ord(c):04X} | {disp} | {freq[c]:,} | {unicodedata.name(c, 'UNKNOWN')} |")
    lines.append("")

missing = {cp: label for cp, label in REQUIRED_ANNOTATIONS.items() if chr(cp) not in freq}
lines += ["## Gap check — required Madani annotation marks", ""]
if missing:
    lines.append("**MISSING from base text** (see RISKS.md R1 — base text carries no pause/structure marks):")
    lines += [f"- U+{cp:04X} {label}" for cp, label in sorted(missing.items())]
else:
    lines.append("All required annotation marks present.")
lines.append("")

out = ROOT / "reports" / "char-inventory.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(lines))
print(f"wrote {out} — {len(freq)} codepoints, {len(missing)} required marks missing")
