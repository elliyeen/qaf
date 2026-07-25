#!/usr/bin/env python3
"""Phase 0 audio completeness audit — Khalaf (Abdur-Rashid Sufi).

Checks (all must pass):
  1. All 114 surah MP3s exist on disk and are non-empty.
  2. Every file probes as valid audio (ffprobe) with sane duration.
  3. audio_files.duration_ms agrees with probed duration (±2s tolerance).
  4. audio_segments: every surah has exactly ayah_count segments,
     numbered 1..ayah_count, monotonic, end>start, last end <= duration+2s.
  5. Total segments == 6236 (Kufi count).

Emits: reports/audio-manifest.json (per-file sha256, size, duration, segment count)
Exit code 0 = pass, 1 = any failure.
"""
import hashlib, json, sqlite3, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
db = sqlite3.connect(ROOT / "qaf.db")
failures = []
manifest = {"recitation": "khalaf_abdur_rashid_sufi", "files": []}

rows = db.execute("""
    SELECT af.surah_id, af.file_path, af.duration_ms, s.ayah_count
    FROM audio_files af JOIN surahs s ON s.id = af.surah_id
    WHERE af.recitation_id = 2 ORDER BY af.surah_id
""").fetchall()

if len(rows) != 114:
    failures.append(f"audio_files has {len(rows)} khalaf rows, expected 114")

total_segments = 0
for surah_id, file_path, db_dur, ayah_count in rows:
    p = ROOT / file_path
    if not p.exists() or p.stat().st_size == 0:
        failures.append(f"surah {surah_id}: file missing or empty: {file_path}")
        continue
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(p)],
        capture_output=True, text=True)
    if probe.returncode != 0 or not probe.stdout.strip():
        failures.append(f"surah {surah_id}: ffprobe failed — corrupt file?")
        continue
    dur_ms = int(float(probe.stdout.strip()) * 1000)
    if db_dur is not None and abs(dur_ms - db_dur) > 2000:
        failures.append(f"surah {surah_id}: probed {dur_ms}ms vs DB {db_dur}ms")

    segs = db.execute("""
        SELECT ase.ayah_number, ase.start_ms, ase.end_ms
        FROM audio_segments ase
        JOIN audio_files af ON af.id = ase.audio_file_id
        WHERE af.recitation_id = 2 AND af.surah_id = ?
        ORDER BY ase.ayah_number
    """, (surah_id,)).fetchall()
    total_segments += len(segs)
    if len(segs) != ayah_count:
        failures.append(f"surah {surah_id}: {len(segs)} segments, expected {ayah_count}")
    prev_end = -1
    for n, (ayah, start, end) in enumerate(segs, 1):
        if ayah != n:
            failures.append(f"surah {surah_id}: segment #{n} numbered {ayah}")
            break
        if end <= start:
            failures.append(f"surah {surah_id} ayah {ayah}: end {end} <= start {start}")
        if start < prev_end:
            failures.append(f"surah {surah_id} ayah {ayah}: overlaps previous segment")
        prev_end = end
    if segs and segs[-1][2] > dur_ms + 2000:
        failures.append(f"surah {surah_id}: last segment ends {segs[-1][2]}ms > file {dur_ms}ms")

    manifest["files"].append({
        "surah": surah_id,
        "path": file_path,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "bytes": p.stat().st_size,
        "duration_ms": dur_ms,
        "segments": len(segs),
    })

if total_segments != 6236:
    failures.append(f"total segments {total_segments}, expected 6236 (Kufi count)")
manifest["total_segments"] = total_segments
manifest["pass"] = not failures
manifest["failures"] = failures

out = ROOT / "reports" / "audio-manifest.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(manifest, indent=1))

print(f"files audited: {len(manifest['files'])}/114, segments: {total_segments}/6236")
if failures:
    print("FAIL:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("PASS — manifest at reports/audio-manifest.json")
