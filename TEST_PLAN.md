# Qaf — MVP Test Plan
**Date:** 2026-06-18

---

## MVP Definition Checklist

```
[ ] cargo build passes clean
[✓] Al-Fatiha (1:1-7) seeded in the database      ← DONE (all 7 ayahs, 29 words, morphology)
[ ] quran-api returns valid JSON for GET /verses/1  ← route is /surah/1, not /verses/1
[ ] quran-mcp responds to at least one tool call
[ ] Mushaf reader loads in a browser and displays Al-Fatiha
[ ] Audio plays for Surah 1 from quranicaudio.com
```

---

## GREEN — Tests You Can Run Right Now

Start the API server first for all curl tests:

```bash
DATABASE_URL=sqlite:qaf.db PORT=3000 cargo run -p quran-api
```

---

### G1 · `cargo build` — workspace compiles

```bash
cargo build 2>&1 | tail -3
# Expected: Finished `dev` profile ... (warnings only, zero errors)
```

**Status: PASS** (4 warnings, 0 errors)

---

### G2 · `cargo test` — all 142 tests pass

```bash
cargo test --workspace 2>&1 | grep -E "^(test result|FAILED)"
# Expected: "test result: ok." on every crate line
```

**Status: PASS** (142/142)

---

### G3 · Health check

```bash
curl -s http://localhost:3000/health | python3 -m json.tool
# Expected:
# { "status": "ok", "version": "0.1.0", "build": "dev", "env": "development" }
```

---

### G4 · Sūrat al-Fātiḥah metadata (MVP equivalent of "GET /verses/1")

```bash
curl -s http://localhost:3000/surah/1 | python3 -m json.tool
# Expected: { "id": 1, "name_ar": "الفاتحة", "name_en": "Al-Fatihah",
#             "revelation_type": "makki", "ayah_count": 7, "ayahs": [...] }
```

---

### G5 · First word of the Quran — Bismi (1:1:1)

```bash
curl -s http://localhost:3000/word/1/1/1 | python3 -m json.tool
# Expected: { "arabic": "بِسْمِ", "transliteration": "bismi", "root": "سمو", ... }
```

---

### G6 · All words in Sūrat al-Fātiḥah

```bash
curl -s http://localhost:3000/surah/1/words | python3 -m json.tool | python3 -c "
import sys, json; d = json.load(sys.stdin)
print(f'word count: {len(d)}')"
# Expected: word count: 29
```

---

### G7 · Root search — رحم (rahm — mercy)

```bash
curl -s "http://localhost:3000/root/%D8%B1%D8%AD%D9%85" | python3 -m json.tool | head -20
# Expected: list of words from Surah 1 (Rahman, Raheem) and throughout the Quran
```

---

### G8 · Morphology for word_id=1

```bash
curl -s http://localhost:3000/morphology/1 | python3 -m json.tool
# Expected: { "pos": "N" or similar, "features": {...}, "source": "mustafa0x/quran-morphology" }
```

---

### G9 · Tadabbur page for 1:1 (Al-Basmalah)

```bash
curl -s http://localhost:3000/tadabbur/1/1 | python3 -m json.tool | head -40
# Expected: { "ayah": {...}, "words": [...], "roots": [...],
#             "reflections": [], "themes": [], "xrefs": [] }
```

---

### G10 · Recitation catalogue

```bash
curl -s http://localhost:3000/recitations | python3 -m json.tool
# Expected: array with 2 entries — hafs and khalaf
```

---

### G11 · Recitation text + tajweed spans for 1:1 (Hafs)

```bash
curl -s http://localhost:3000/ayah/1/1/recitation/hafs | python3 -m json.tool
# Expected: {
#   "surah": 1, "ayah": 1,
#   "recitation": { "name": "hafs", ... },
#   "text": "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ",
#   "spans": [...],
#   "colors": {...}
# }
```

---

### G12 · Recitation text for 1:1 (Khalaf)

```bash
curl -s http://localhost:3000/ayah/1/1/recitation/khalaf | python3 -m json.tool
# Expected: same shape as G11 but recitation.name = "khalaf"
```

---

### G13 · Bounds validation — surah out of range

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/surah/115
# Expected: 400
```

---

### G14 · Bounds validation — ayah out of range

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/word/1/8/1
# Expected: 400 (Al-Fatiha has 7 ayahs, not 8)
```

---

### G15 · Search — diacritic-insensitive lemma search

```bash
curl -s "http://localhost:3000/search?q=رحم&field=root" | python3 -m json.tool | python3 -c "
import sys, json; d = json.load(sys.stdin)
print(f'results: {len(d)}')"
# Expected: results: N (multiple, from across the full Quran)
```

---

### G16 · Juz 1 metadata

```bash
curl -s http://localhost:3000/juz/1 | python3 -m json.tool
# Expected: { "id": 1, "name_ar": "...", "first_page": ..., "last_page": ...,
#             "start": {"surah": 1, "ayah": 1}, "end": {...} }
```

---

### G17 · Page 1 (Mushaf page)

```bash
curl -s http://localhost:3000/page/1 | python3 -m json.tool
# Expected: { "page": 1, "juz_id": 1, "ayahs": [...] }
```

---

### G18 · MCP server responds to `get_word` tool call

```bash
# Start MCP server:
# DATABASE_URL=sqlite:qaf.db cargo run -p quran-mcp

# Then send a JSON-RPC initialize + tool call over stdin:
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.0.1"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_word","arguments":{"surah":1,"ayah":1,"position":1}}}' \
  | DATABASE_URL=sqlite:qaf.db cargo run -p quran-mcp 2>/dev/null

# Expected last JSON object contains:
# { "result": { "content": [{ "text": "{\"arabic\":\"بِسْمِ\"...}" }] } }
```

---

### G19 · MCP `get_ayah_words` for Al-Fatiha 1:1

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.0.1"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_ayah_words","arguments":{"surah":1,"ayah":1}}}' \
  | DATABASE_URL=sqlite:qaf.db cargo run -p quran-mcp 2>/dev/null
# Expected: array of 4 word objects with arabic, root, morphology
```

---

### G20 · Audio file exists on disk for Surah 1

```bash
ls -lh data/audio/khalaf/001.mp3
# Expected: file exists, non-zero size
```

---

## RED — Blockers That Must Be Fixed Before MVP

Ranked by priority.

---

### R1 · No frontend (Mushaf reader) — CRITICAL

**Symptom:** `./mushaf-khalaf-mvp.jsx`, `./frontend/`, and `./qaf-web/` do not exist.
The MVP cannot be demonstrated in a browser.

**Fix:** Build `mushaf-khalaf-mvp.jsx` — a single React file that:
- Fetches Al-Fatiha words from `GET /surah/1/words`
- Renders the 7 ayahs in Uthmani script (right-to-left)
- Plays audio from the Khalaf MP3 on disk or quranicaudio.com fallback

---

### R2 · Audio not reachable via HTTP — HIGH

**Symptom:** MP3 files exist at `data/audio/khalaf/001.mp3` but no static file server
is configured. The React frontend cannot `fetch()` or `<audio src>` a local file path.

**Fix (option A — simplest):** Add a static file route to `quran-api`:
```rust
// In routes.rs, add:
.nest_service("/audio", tower_http::services::ServeDir::new("data/audio"))
```
Then audio URL becomes `http://localhost:3000/audio/khalaf/001.mp3`.

**Fix (option B — MVP shortcut):** Skip local serving; use quranicaudio.com direct URL
in the frontend:
```
https://server16.mp3quran.net/download/soufi/Rewayat-Khalaf-A-n-Hamzah/001.mp3
```
No server changes needed. Works immediately. Requires internet.

---

### R3 · MVP spec references nonexistent route `GET /verses/1` — MEDIUM

**Symptom:** The MVP definition says "quran-api returns valid JSON for GET /verses/1".
No such route exists. The correct route is `GET /surah/1`.

**Fix:** Update the MVP definition. The route `GET /surah/1` already passes.
No code change needed — documentation fix only.

---

### R4 · MCP tools have zero automated tests — LOW

**Symptom:** `quran-mcp` has 0 unit tests. Tools are exercised only by building.
A regression in `quran-db::queries` would not be caught at the MCP layer.

**Fix:** Add one in-process unit test per tool in `crates/quran-mcp/src/server.rs`
using `sqlite::memory:` and the migration macro (same pattern as `quran-db` tests).

---

### R5 · Dead-code irab input structs in `quran-mcp/schema.rs` — LOW

**Symptom:** `GetWordIrabInput`, `GetAyahIrabInput`, `AddIrabInput` are defined
(lines 96–117) but never used. The irab tools exist in the REST API but are not
wired to the MCP server.

**Fix (option A):** Delete the dead structs — they serve no purpose yet.
**Fix (option B):** Implement the 3 irab tools in `server.rs` to match the REST API.

---

### R6 · `word_segments` table is empty — LOW

**Symptom:** 0 rows in `word_segments`. The QAC prefix/stem/suffix segmentation
import (`seed_tajweed` binary) has not been run against the full corpus.

**Impact on MVP:** The `get_word` and `get_ayah_words` MCP tools return morphology
from the `morphology` table (77,429 rows — complete). The `word_segments` table is
a richer second representation. MVP does not strictly require it.

**Fix:** Run the `seed_tajweed` binary against the QAC `.txt` source files.
Verify with: `sqlite3 qaf.db "SELECT COUNT(*) FROM word_segments;"`

---

## MVP Sign-Off Sequence

Run these in order. All must pass before calling MVP complete.

```bash
# 1. Backend
cargo build 2>&1 | grep -c "^error" | xargs -I{} test {} -eq 0 && echo "BUILD OK"
cargo test --workspace 2>&1 | grep "FAILED" | wc -l | xargs -I{} test {} -eq 0 && echo "TESTS OK"

# 2. Start API
DATABASE_URL=sqlite:qaf.db PORT=3000 cargo run -p quran-api &
sleep 2

# 3. Al-Fatiha data
curl -s http://localhost:3000/surah/1 | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['ayah_count']==7; print('AL-FATIHA OK')"

# 4. Word-level data
curl -s http://localhost:3000/word/1/1/1 | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['arabic']=='بِسْمِ'; print('WORD OK')"

# 5. MCP — one tool call
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.0.1"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_word","arguments":{"surah":1,"ayah":1,"position":1}}}' \
  | DATABASE_URL=sqlite:qaf.db cargo run -p quran-mcp 2>/dev/null | grep -q "bismi" && echo "MCP OK"

# 6. Frontend — manual
# Open mushaf-khalaf-mvp.jsx in browser (or via local server)
# Verify Al-Fatiha renders in Arabic script
# Verify audio plays for Surah 1

# 7. Audio
ls data/audio/khalaf/001.mp3 && echo "AUDIO FILE OK"
```
