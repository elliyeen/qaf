#!/usr/bin/env python3
"""
align_full.py — forced-alignment full run (114 surahs).

Replaces the energy-valley heuristic in ingest.py with word-level
faster-whisper transcription + sequential alignment against the known
ayah word sequence (see scripts/align_pilot.py for the pilot version
this was validated against — Al-Fatiha matched cleanly, and fixed a
real bug where the old heuristic overextended ayah 7 across trailing
silence to end-of-file).

Writes reports/audio-align-manifest.json incrementally (one surah at a
time) so a crash/interrupt doesn't lose prior work. Does NOT touch
qaf.db — review the manifest first, then a separate load step applies
it to audio_segments.
"""
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from faster_whisper import WhisperModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "qaf.db"
AUDIO_DIR = PROJECT_ROOT / "data" / "audio" / "khalaf"
MANIFEST_PATH = PROJECT_ROOT / "reports" / "audio-align-manifest.json"

ARABIC_DIACRITICS = re.compile("[ً-ْٓ-ٰٟۖ-ۭࣔ-ࣿ]")
TATWEEL = "ـ"


def normalize(word: str) -> str:
    w = ARABIC_DIACRITICS.sub("", word)
    w = w.replace(TATWEEL, "")
    w = re.sub("[إأآٱ]", "ا", w)
    w = w.replace("ى", "ي").replace("ة", "ه")
    w = re.sub(r"[^ء-ي]", "", w)
    return w


def load_ayah_words(surah_id: int) -> list[tuple[int, str]]:
    with sqlite3.connect(str(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT ayah_number, text_qpc FROM ayahs WHERE surah_id=? ORDER BY ayah_number",
            (surah_id,),
        ).fetchall()
    out = []
    for ayah_num, text in rows:
        for tok in text.split():
            n = normalize(tok)
            if n:
                out.append((ayah_num, n))
    return out


def transcribe(mp3: Path, model: WhisperModel) -> list[tuple[str, float, float]]:
    segments, _ = model.transcribe(
        str(mp3), language="ar", word_timestamps=True, vad_filter=True
    )
    words = []
    for seg in segments:
        for w in seg.words:
            n = normalize(w.word)
            if n:
                words.append((n, w.start, w.end))
    return words


def align(
    expected: list[tuple[int, str]], heard: list[tuple[str, float, float]]
) -> list[tuple[int, float, float]]:
    ayah_bounds: dict[int, list[float]] = {}
    hi = 0
    LOOKAHEAD = 6
    for ayah_num, exp_word in expected:
        found = None
        for lookahead in range(LOOKAHEAD):
            idx = hi + lookahead
            if idx >= len(heard):
                break
            heard_word, start, end = heard[idx]
            if (
                heard_word == exp_word
                or heard_word.startswith(exp_word)
                or exp_word.startswith(heard_word)
            ):
                found = (idx, start, end)
                break
        if found is None:
            continue
        idx, start, end = found
        hi = idx + 1
        b = ayah_bounds.setdefault(ayah_num, [start, end])
        b[0] = min(b[0], start)
        b[1] = max(b[1], end)

    result = []
    for ayah_num in sorted(ayah_bounds):
        s, e = ayah_bounds[ayah_num]
        result.append((ayah_num, s, e))
    return result


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text())
    return {"surahs": {}}


def save_manifest(manifest: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))


def main():
    manifest = load_manifest()
    done = set(int(k) for k in manifest["surahs"])

    print("Loading whisper model (small, int8, cpu)...")
    model = WhisperModel("small", device="cpu", compute_type="int8")

    with sqlite3.connect(str(DB_PATH)) as conn:
        ayah_counts = dict(conn.execute("SELECT id, ayah_count FROM surahs"))

    for surah_id in range(1, 115):
        if surah_id in done:
            print(f"[{surah_id:3}/114] already in manifest, skip")
            continue

        mp3 = AUDIO_DIR / f"{surah_id:03d}.mp3"
        if not mp3.exists():
            print(f"[{surah_id:3}/114] MISSING mp3")
            manifest["surahs"][str(surah_id)] = {"status": "MISSING_MP3"}
            save_manifest(manifest)
            continue

        t0 = time.time()
        expected = load_ayah_words(surah_id)
        n_ayahs = ayah_counts[surah_id]

        try:
            heard = transcribe(mp3, model)
            aligned = align(expected, heard)
        except Exception as exc:
            print(f"[{surah_id:3}/114] ERROR: {exc}")
            manifest["surahs"][str(surah_id)] = {"status": f"ERROR: {exc}"}
            save_manifest(manifest)
            continue

        found_ayahs = {a for a, _, _ in aligned}
        missing = sorted(set(range(1, n_ayahs + 1)) - found_ayahs)
        status = "exact" if not missing else f"MISSING({len(missing)})"

        manifest["surahs"][str(surah_id)] = {
            "status": status,
            "missing_ayahs": missing,
            "segments": [{"ayah": a, "start_ms": int(s * 1000), "end_ms": int(e * 1000)} for a, s, e in aligned],
        }
        save_manifest(manifest)

        dt = time.time() - t0
        print(f"[{surah_id:3}/114] {n_ayahs:3} ayahs  [{status}]  {dt:5.1f}s")

    print("\nDone. Manifest at", MANIFEST_PATH)
    flagged = {k: v for k, v in manifest["surahs"].items() if v.get("status") not in ("exact",)}
    if flagged:
        print(f"{len(flagged)} surah(s) need review:")
        for k, v in flagged.items():
            print(f"  surah {k}: {v.get('status')}")
    else:
        print("All 114 surahs aligned cleanly.")


if __name__ == "__main__":
    main()
