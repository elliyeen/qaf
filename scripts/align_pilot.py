#!/usr/bin/env python3
"""
align_pilot.py — forced-alignment pilot for Khalaf audio ayah timing.

Replaces the energy-valley heuristic (ingest.py) with real speech-to-text
alignment: transcribe the mp3 with faster-whisper (word-level timestamps),
then walk the known ayah word sequence and consume transcribed words in
order, taking the end-timestamp of the last word consumed for each ayah
as that ayah's boundary.

Usage: .venv-align/bin/python3 scripts/align_pilot.py <surah_id>
"""
import re
import sqlite3
import sys
from pathlib import Path

from faster_whisper import WhisperModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "qaf.db"
AUDIO_DIR = PROJECT_ROOT / "data" / "audio" / "khalaf"

ARABIC_DIACRITICS = re.compile(
    "[ً-ْٓ-ٰٟۖ-ۭࣔ-ࣿ]"
)
TATWEEL = "ـ"


def normalize(word: str) -> str:
    w = ARABIC_DIACRITICS.sub("", word)
    w = w.replace(TATWEEL, "")
    w = re.sub("[إأآٱ]", "ا", w)
    w = w.replace("ى", "ي").replace("ة", "ه")
    w = re.sub(r"[^ء-ي]", "", w)
    return w


def load_ayah_words(surah_id: int) -> list[tuple[int, str]]:
    """Returns [(ayah_number, normalized_word), ...] in reading order."""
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
    """
    Greedy sequential alignment: walk expected words in order, consuming
    heard words. Skips unmatched heard words (e.g. isti'adhah preamble,
    filler, whisper hallucinations) by scanning ahead for the next match
    within a bounded lookahead window.
    """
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
            if heard_word == exp_word or heard_word.startswith(exp_word) or exp_word.startswith(heard_word):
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


def main():
    surah_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    mp3 = AUDIO_DIR / f"{surah_id:03d}.mp3"
    print(f"Loading whisper model (small)...")
    model = WhisperModel("small", device="cpu", compute_type="int8")

    print(f"Transcribing {mp3.name} ...")
    heard = transcribe(mp3, model)
    print(f"  {len(heard)} words heard")

    expected = load_ayah_words(surah_id)
    n_ayahs = expected[-1][0]
    print(f"  {len(expected)} words expected across {n_ayahs} ayahs")

    aligned = align(expected, heard)
    print(f"\n{'ayah':>4}  {'start':>8}  {'end':>8}")
    for ayah_num, s, e in aligned:
        print(f"{ayah_num:>4}  {s:8.2f}  {e:8.2f}")

    missing = set(range(1, n_ayahs + 1)) - {a for a, _, _ in aligned}
    if missing:
        print(f"\nMISSING ayahs (no alignment found): {sorted(missing)}")


if __name__ == "__main__":
    main()
