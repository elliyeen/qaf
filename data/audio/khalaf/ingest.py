#!/usr/bin/env python3
"""
ingest.py — Download all 114 Soufi / Khalaf An Hamzah surahs and extract
ayah-level timestamps into qaf.db.

Strategy
--------
Silence detection fails on this recording because the noise floor (reverb +
room ambience) is too high for reliable silence thresholding.  Instead we:

  1. Decode each MP3 to mono 4 kHz 16-bit PCM (via ffmpeg stdout).
  2. Compute RMS energy in 50 ms frames (pure Python, no numpy).
  3. Smooth with a 600 ms sliding window to suppress within-ayah breaths.
  4. Pick the N deepest local energy valleys (with a minimum-gap constraint)
     as candidate ayah boundaries.
  5. Try N = ayah_count (expecting one ta'awwudh prefix segment) then
     N = ayah_count - 1 (exact match).  First clean result wins.

Usage (from project root):
    python3 data/audio/khalaf/ingest.py
"""

import json
import math
import sqlite3
import struct
import subprocess
import sys
import time
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
PROJECT_ROOT  = Path(__file__).resolve().parents[3]
AUDIO_DIR     = PROJECT_ROOT / "data" / "audio" / "khalaf"
DB_PATH       = PROJECT_ROOT / "qaf.db"
BASE_URL      = "https://server16.mp3quran.net/download/soufi/Rewayat-Khalaf-A-n-Hamzah"
RECITATION_ID = 2       # khalaf row in recitations table
DOWNLOAD_DELAY = 1.5    # seconds between downloads (be a good citizen)

# PCM decode settings
PCM_RATE   = 4000   # Hz — enough resolution for energy profiling, low pipe volume
FRAME_MS   = 50     # ms per energy frame
SMOOTH_MS  = 600    # ms smoothing window (suppresses within-ayah breaths)


# ── PCM energy helpers ────────────────────────────────────────────────────────

def rms_frames(mp3_path: Path) -> tuple[list[int], list[float]]:
    """
    Decode MP3 to mono PCM and return (times_ms, rms_per_frame).
    times_ms[i] is the start time in ms of frame i.
    """
    r = subprocess.run(
        ["ffmpeg", "-i", str(mp3_path),
         "-ar", str(PCM_RATE), "-ac", "1", "-f", "s16le", "-"],
        capture_output=True,
    )
    raw = r.stdout
    n_samples = len(raw) // 2
    samples = struct.unpack(f"<{n_samples}h", raw)

    frame_samples = PCM_RATE * FRAME_MS // 1000
    times_ms: list[int] = []
    rms_vals: list[float] = []

    for i in range(0, n_samples - frame_samples, frame_samples):
        chunk = samples[i : i + frame_samples]
        rms = math.sqrt(sum(s * s for s in chunk) / len(chunk))
        times_ms.append(i * 1000 // PCM_RATE)
        rms_vals.append(rms)

    return times_ms, rms_vals


def moving_avg(values: list[float], window: int) -> list[float]:
    """Symmetric sliding average (pure Python)."""
    n = len(values)
    half = window // 2
    result = []
    for i in range(n):
        lo, hi = max(0, i - half), min(n, i + half + 1)
        result.append(sum(values[lo:hi]) / (hi - lo))
    return result


def find_valleys(
    times_ms: list[int],
    energies: list[float],
    n: int,
    min_gap_ms: int,
) -> list[int]:
    """
    Return the n deepest local energy minima, each at least min_gap_ms apart.
    Returns a sorted list of times in ms.
    """
    smooth_win = max(4, SMOOTH_MS // FRAME_MS)
    smoothed   = moving_avg(energies, smooth_win)

    # Collect all local minima (valley: lower than both neighbours)
    candidates: list[tuple[float, int, int]] = []  # (energy, time_ms, frame_idx)
    for i in range(1, len(smoothed) - 1):
        if smoothed[i] <= smoothed[i - 1] and smoothed[i] <= smoothed[i + 1]:
            candidates.append((smoothed[i], times_ms[i], i))

    candidates.sort()  # ascending energy → deepest valleys first

    min_gap_frames = max(1, min_gap_ms // FRAME_MS)
    selected_times: list[int] = []
    selected_idxs:  list[int] = []

    for _energy, t, idx in candidates:
        if all(abs(idx - j) >= min_gap_frames for j in selected_idxs):
            selected_times.append(t)
            selected_idxs.append(idx)
        if len(selected_times) == n:
            break

    selected_times.sort()
    return selected_times


# ── Segment → ayah mapping ────────────────────────────────────────────────────

def boundaries_to_segs(
    boundaries: list[int], duration_ms: int
) -> list[tuple[int, int]]:
    pts = [0] + boundaries + [duration_ms]
    return [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def map_to_ayahs(
    segments: list[tuple[int, int]], ayah_count: int
) -> tuple[list[tuple[int, int, int]], str]:
    """
    Map segments to ayahs.  Returns ([(ayah_num, start_ms, end_ms), ...], tag).
    """
    diff = len(segments) - ayah_count
    if diff == 0:
        return [(i + 1, s, e) for i, (s, e) in enumerate(segments)], "exact"
    if diff == 1:
        return [(i + 1, s, e) for i, (s, e) in enumerate(segments[1:])], "+1"
    if diff == 2:
        return [(i + 1, s, e) for i, (s, e) in enumerate(segments[1:-1])], "+2"
    return [], f"MISMATCH({len(segments)}/{ayah_count})"


def segment_surah(
    mp3: Path, duration_ms: int, ayah_count: int
) -> tuple[list[tuple[int, int, int]], str]:
    """
    Decode, profile, and return ([(ayah, start_ms, end_ms)], status).
    Tries finding ayah_count valleys first (expect +1 ta'awwudh prefix),
    then ayah_count-1 (exact), then ayah_count+1 (extra segment at end too).
    """
    times_ms, energies = rms_frames(mp3)
    if not energies:
        return [], "PCM_EMPTY"

    # Minimum gap between boundaries: 40% of average ayah duration
    avg_ayah_ms  = duration_ms // (ayah_count + 1)
    min_gap_ms   = max(800, int(avg_ayah_ms * 0.4))

    for n_valleys in (ayah_count, ayah_count - 1, ayah_count + 1):
        if n_valleys < 1:
            continue
        boundaries = find_valleys(times_ms, energies, n_valleys, min_gap_ms)
        if len(boundaries) < n_valleys:
            continue  # not enough distinct valleys found
        segments = boundaries_to_segs(boundaries, duration_ms)
        mapped, status = map_to_ayahs(segments, ayah_count)
        if mapped:
            return mapped, status

    return [], "VALLEY_FAIL"


# ── Download ──────────────────────────────────────────────────────────────────

def probe_duration_ms(path: Path) -> int:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return int(float(json.loads(r.stdout)["format"]["duration"]) * 1000)


def download(surah_id: int, path: Path) -> bool:
    url = f"{BASE_URL}/{surah_id:03d}.mp3"
    r = subprocess.run(
        ["curl", "-fsSL", "--retry", "3", "-o", str(path), url],
        capture_output=True,
    )
    return r.returncode == 0 and path.stat().st_size > 10_000


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    review: list[str] = []

    with sqlite3.connect(str(DB_PATH)) as conn:
        surah_info: dict[int, int] = {
            row[0]: row[1]
            for row in conn.execute("SELECT id, ayah_count FROM surahs ORDER BY id")
        }
        if not surah_info:
            sys.exit("ERROR: surahs table is empty — run structure import first.")

        print(f"Processing 114 surahs → {AUDIO_DIR}\n")

        for surah_id in range(1, 115):
            ayah_count = surah_info.get(surah_id)
            if ayah_count is None:
                print(f"[{surah_id:3}/114] SKIP — not in surahs table")
                continue

            mp3   = AUDIO_DIR / f"{surah_id:03d}.mp3"
            label = f"[{surah_id:3}/114]"

            # ── Download ──
            if mp3.exists() and mp3.stat().st_size > 10_000:
                print(f"{label} on disk", end="  ", flush=True)
            else:
                print(f"{label} downloading ...", end="  ", flush=True)
                if not download(surah_id, mp3):
                    print("DOWNLOAD FAILED")
                    review.append(f"surah {surah_id:3}: download failed")
                    continue
                print(f"OK ({mp3.stat().st_size // 1024} KB)", end="  ")
                time.sleep(DOWNLOAD_DELAY)

            # ── Probe ──
            try:
                duration_ms = probe_duration_ms(mp3)
            except Exception as exc:
                print(f"PROBE ERROR: {exc}")
                review.append(f"surah {surah_id:3}: ffprobe failed")
                continue

            # ── Segment ──
            mapped, status = segment_surah(mp3, duration_ms, ayah_count)
            dur_s = duration_ms / 1000
            print(f"{dur_s:7.1f}s  {ayah_count} ayahs  [{status}]")

            if not mapped:
                review.append(f"surah {surah_id:3}: {status} ({dur_s:.0f}s)")
                continue

            # ── DB insert ──
            conn.execute(
                "INSERT OR IGNORE INTO audio_files "
                "(recitation_id, surah_id, file_path, source_url, duration_ms) "
                "VALUES (?,?,?,?,?)",
                (RECITATION_ID, surah_id,
                 f"data/audio/khalaf/{surah_id:03d}.mp3",
                 f"{BASE_URL}/{surah_id:03d}.mp3",
                 duration_ms),
            )
            file_id = conn.execute(
                "SELECT id FROM audio_files WHERE recitation_id=? AND surah_id=?",
                (RECITATION_ID, surah_id),
            ).fetchone()[0]

            conn.executemany(
                "INSERT OR IGNORE INTO audio_segments "
                "(audio_file_id, ayah_number, start_ms, end_ms) VALUES (?,?,?,?)",
                [(file_id, ayah_num, s, e) for ayah_num, s, e in mapped],
            )
            conn.commit()

    # ── Summary ──
    print("\n" + "─" * 60)
    if review:
        review_path = AUDIO_DIR / "review.log"
        review_path.write_text("\n".join(review) + "\n")
        print(f"\n{len(review)} surah(s) flagged for review → {review_path}")
        for line in review:
            print(f"  {line}")
    else:
        print("All 114 surahs processed cleanly.")


if __name__ == "__main__":
    main()
