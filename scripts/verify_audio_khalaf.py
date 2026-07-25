#!/usr/bin/env python3
"""R7 audit — Khalaf audio provenance verification (Abdur-Rashid Sufi).

Read-only audit. Opens qaf.db with mode=ro, never writes to it. Machine
checks with ffmpeg/ffprobe only — findings, no fixes.

Checks:
  1. Basmalah junctions — Hamzah reads consecutive surahs WITHOUT basmalah.
     For surahs 2–114 (except 9), analyze the lead-in audio before the
     ayah-1 segment: silence/energy burst analysis flags whether a basmalah
     (and/or isti'adhah) appears to be recited in the lead-in.
  2. Saktah sites (18:1, 36:52, 69:28, 75:27, 83:14) — the four/five famous
     Hafs sakt sites. Hafs alone among the canonical readers observes these;
     a clear sakt-like pause here is a provenance red flag (Hafs audio
     mislabeled as Khalaf). Silence detection inside each ayah segment plus
     the junction into the next ayah, timestamps reported.
  3. Segment-boundary sanity on surahs 1, 18, 36, 67, 78 — contiguity,
     no overlaps, and boundary cuts landing in low-energy regions
     (a cut mid-speech means bad timing data).

Emits: reports/audio-verification.json, reports/audio-verification.md
Exit code 0 = ran to completion (FLAGs are findings, not failures);
1 = audit could not run (missing files/tools).
"""
import json
import re
import sqlite3
import statistics
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_URI = f"file:{ROOT / 'qaf.db'}?mode=ro"
RECITATION_ID = 2  # khalaf_abdur_rashid_sufi (matches audit_audio.py)

# --- tunables -----------------------------------------------------------
LEAD_NOISE_DB = -40      # silencedetect threshold for lead-in analysis
LEAD_MIN_SIL_MS = 300    # min silence to split lead-in speech bursts
LEAD_MIN_BURST_MS = 400  # ignore blips shorter than this
SAKT_NOISE_DB = -35      # sakt pauses are quiet but brief
SAKT_MIN_SIL_MS = 150    # detect pauses >= 150 ms
SAKT_EDGE_MS = 200       # ignore pauses touching segment edges
CUT_WINDOW_MS = 150      # energy window outside each boundary cut
CUT_SPEECH_DB = -35.0    # mean volume above this at a cut => cut mid-speech

SAKT_SITES = [
    # (surah, ayah, note on the Hafs sakt at/after this ayah)
    (18, 1, "Hafs sakt at junction 18:1→18:2 (ʿiwajā ۜ qayyimā)"),
    (36, 52, "Hafs sakt mid-ayah (min marqadinā ۜ hādhā)"),
    (69, 28, "Hafs sakt at junction 69:28→69:29 (māliyah ۜ halaka)"),
    (75, 27, "Hafs sakt mid-ayah (man ۜ rāq)"),
    (83, 14, "Hafs sakt mid-ayah (bal ۜ rāna)"),
]
BOUNDARY_SURAHS = [1, 18, 36, 67, 78]


def die(msg):
    print(f"FATAL: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def silences(path, start_ms, dur_ms, noise_db, min_sil_ms):
    """Run ffmpeg silencedetect on a slice; return [(start_s, end_s)] relative
    to slice start. Trailing open silence is closed at slice end."""
    dur_s = dur_ms / 1000.0
    cmd = ["ffmpeg", "-v", "info", "-nostats",
           "-ss", f"{start_ms / 1000.0:.3f}", "-i", str(path),
           "-t", f"{dur_s:.3f}",
           "-af", f"silencedetect=noise={noise_db}dB:d={min_sil_ms / 1000.0}",
           "-f", "null", "-"]
    p = run(cmd)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg silencedetect failed on {path}: {p.stderr[-300:]}")
    starts = [float(m) for m in re.findall(r"silence_start: (-?[\d.]+)", p.stderr)]
    ends = [float(m) for m in re.findall(r"silence_end: (-?[\d.]+)", p.stderr)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur_s
        out.append((max(s, 0.0), min(e, dur_s)))
    return out


def speech_bursts(path, start_ms, dur_ms, noise_db=LEAD_NOISE_DB,
                  min_sil_ms=LEAD_MIN_SIL_MS):
    """Complement of detected silences over the slice → speech bursts
    [(start_s, end_s)], relative to slice start, blips dropped."""
    dur_s = dur_ms / 1000.0
    sil = silences(path, start_ms, dur_ms, noise_db, min_sil_ms)
    bursts, cursor = [], 0.0
    for s, e in sil:
        if s > cursor:
            bursts.append((cursor, s))
        cursor = max(cursor, e)
    if cursor < dur_s:
        bursts.append((cursor, dur_s))
    return [(s, e) for s, e in bursts if (e - s) * 1000 >= LEAD_MIN_BURST_MS]


def mean_volume_db(path, start_ms, width_ms=CUT_WINDOW_MS):
    """Mean volume (dB) of the width_ms window starting at start_ms."""
    start_s = max(start_ms, 0) / 1000.0
    cmd = ["ffmpeg", "-v", "info", "-nostats",
           "-ss", f"{start_s:.3f}", "-i", str(path),
           "-t", f"{width_ms / 1000.0:.3f}",
           "-af", "volumedetect", "-f", "null", "-"]
    p = run(cmd)
    m = re.search(r"mean_volume: (-?[\d.]+) dB", p.stderr)
    return float(m.group(1)) if m else None


def fmt_ts(ms):
    s = ms / 1000.0
    return f"{int(s // 60)}:{s % 60:06.3f}"


# --- load DB (read-only) ------------------------------------------------
db = sqlite3.connect(DB_URI, uri=True)
rows = db.execute("""
    SELECT af.surah_id, af.file_path, af.duration_ms, s.ayah_count
    FROM audio_files af JOIN surahs s ON s.id = af.surah_id
    WHERE af.recitation_id = ? ORDER BY af.surah_id
""", (RECITATION_ID,)).fetchall()
if len(rows) != 114:
    die(f"expected 114 khalaf audio_files rows, got {len(rows)}")
files = {r[0]: {"path": ROOT / r[1], "duration_ms": r[2], "ayah_count": r[3]}
         for r in rows}

def segments(surah):
    return db.execute("""
        SELECT ase.ayah_number, ase.start_ms, ase.end_ms
        FROM audio_segments ase
        JOIN audio_files af ON af.id = ase.audio_file_id
        WHERE af.recitation_id = ? AND af.surah_id = ?
        ORDER BY ase.ayah_number
    """, (RECITATION_ID, surah)).fetchall()

for surah, f in files.items():
    if not f["path"].exists():
        die(f"missing audio file for surah {surah}: {f['path']}")

report = {
    "audit": "R7 khalaf audio provenance verification",
    "recitation": "khalaf_abdur_rashid_sufi (mp3quran server16)",
    "date": str(date.today()),
    "read_only": True,
    "params": {
        "lead_noise_db": LEAD_NOISE_DB, "lead_min_sil_ms": LEAD_MIN_SIL_MS,
        "lead_min_burst_ms": LEAD_MIN_BURST_MS,
        "sakt_noise_db": SAKT_NOISE_DB, "sakt_min_sil_ms": SAKT_MIN_SIL_MS,
        "cut_window_ms": CUT_WINDOW_MS, "cut_speech_db": CUT_SPEECH_DB,
    },
}

# --- Check 1: basmalah lead-in analysis ---------------------------------
print("Check 1 — lead-in / basmalah analysis (surahs 2–114, excl. 9)")
lead_results = []
for surah in range(2, 115):
    if surah == 9:
        continue
    f = files[surah]
    segs = segments(surah)
    lead_ms = segs[0][1]  # start_ms of ayah 1
    entry = {"surah": surah, "lead_ms": lead_ms}
    if lead_ms < 800:
        entry.update(bursts=[], speech_ms=0,
                     verdict="NO_ROOM_FOR_BASMALAH", confidence="high")
        # is the basmalah embedded inside the ayah-1 segment instead?
        seg1_dur = segs[0][2] - segs[0][1]
        probe = speech_bursts(f["path"], segs[0][1], min(seg1_dur, 25000))
        entry["seg1_dur_ms"] = seg1_dur
        entry["seg1_bursts"] = [
            {"start_ms": round(s * 1000), "dur_ms": round((e - s) * 1000)}
            for s, e in probe]
        if len(probe) >= 2:
            entry["verdict"] = "NO_LEAD_BASMALAH_MAY_BE_INSIDE_AYAH1_SEGMENT"
            entry["confidence"] = "low"
    else:
        bursts = speech_bursts(f["path"], 0, lead_ms)
        speech_ms = round(sum((e - s) * 1000 for s, e in bursts))
        entry["bursts"] = [
            {"start_ms": round(s * 1000), "end_ms": round(e * 1000),
             "dur_ms": round((e - s) * 1000)} for s, e in bursts]
        entry["speech_ms"] = speech_ms
        if not bursts:
            entry.update(verdict="SILENT_LEAD", confidence="high")
        elif len(bursts) == 1 and speech_ms < 3000:
            entry.update(verdict="SHORT_PHRASE_UNCLEAR", confidence="low")
        elif len(bursts) == 1:
            entry.update(verdict="ONE_PHRASE_LIKELY_BASMALAH",
                         confidence="medium")
        else:
            entry.update(verdict="MULTI_PHRASE_LIKELY_ISTIADHAH_PLUS_BASMALAH",
                         confidence="medium")
    lead_results.append(entry)
    print(f"  {surah:3d}: lead {lead_ms:6d} ms  "
          f"{len(entry['bursts'])} burst(s)  {entry['verdict']}")

flagged_leads = [e for e in lead_results
                 if e["verdict"] not in ("NO_ROOM_FOR_BASMALAH", "SILENT_LEAD")]
report["check1_basmalah_leadins"] = {
    "surahs_checked": len(lead_results),
    "flagged": len(flagged_leads),
    "results": lead_results,
}

# --- Check 2: Hafs sakt sites -------------------------------------------
print("Check 2 — sakt sites (Hafs-only sites; presence = provenance flag)")
sakt_results = []
for surah, ayah, note in SAKT_SITES:
    f = files[surah]
    segs = {a: (s, e) for a, s, e in segments(surah)}
    if ayah not in segs:
        die(f"no segment for {surah}:{ayah}")
    seg_start, seg_end = segs[ayah]
    nxt = segs.get(ayah + 1)
    # analysis window: the ayah segment plus 3 s into the next ayah,
    # so junction sakt (18:1→2, 69:28→29) is visible too
    win_end = min(nxt[0] + 3000, nxt[1]) if nxt else seg_end
    win_dur = win_end - seg_start
    sil = silences(f["path"], seg_start, win_dur,
                   SAKT_NOISE_DB, SAKT_MIN_SIL_MS)
    pauses = []
    for s, e in sil:
        abs_s, abs_e = seg_start + s * 1000, seg_start + e * 1000
        if abs_s < seg_start + SAKT_EDGE_MS:
            continue  # leading edge of segment
        if abs_e > win_end - SAKT_EDGE_MS:
            continue  # trailing edge of window
        if nxt and seg_end - SAKT_EDGE_MS <= abs_s <= nxt[0] + SAKT_EDGE_MS:
            loc = f"junction {ayah}->{ayah+1}"
        elif abs_e <= seg_end:
            loc = f"within {surah}:{ayah}"
        else:
            loc = f"within {surah}:{ayah+1}"
        pauses.append({
            "abs_start": fmt_ts(abs_s), "abs_end": fmt_ts(abs_e),
            "abs_start_ms": round(abs_s), "dur_ms": round(abs_e - abs_s),
            "location": loc,
        })
    verdict = "PAUSES_FOUND" if pauses else "NO_MID_PAUSE"
    sakt_results.append({
        "site": f"{surah}:{ayah}", "note": note,
        "segment_ms": [seg_start, seg_end],
        "window_ms": [seg_start, win_end],
        "pauses": pauses, "verdict": verdict,
    })
    print(f"  {surah}:{ayah}  {verdict}  ({len(pauses)} pause(s))")
report["check2_sakt_sites"] = sakt_results

# --- Check 3: segment-boundary sanity -----------------------------------
print("Check 3 — segment-boundary sanity (surahs 1, 18, 36, 67, 78)")
boundary_results = []
for surah in BOUNDARY_SURAHS:
    f = files[surah]
    segs = segments(surah)
    overlaps, gaps, bad_cuts = [], [], []
    for i in range(len(segs) - 1):
        a_num, a_start, a_end = segs[i]
        b_num, b_start, b_end = segs[i + 1]
        gap = b_start - a_end
        gaps.append(gap)
        if gap < 0:
            overlaps.append({"between": f"{a_num}->{b_num}", "overlap_ms": -gap})
        # asymmetric windows: speech AFTER an end-cut means the ayah's tail
        # was clipped; speech BEFORE a start-cut means the onset was clipped.
        # (Energy inside the segment right at the cut is fine — tight cut.)
        for label, win_start, cut in (
                ("end", a_end, a_end),
                ("start", b_start - CUT_WINDOW_MS, b_start)):
            vol = mean_volume_db(f["path"], win_start)
            if vol is not None and vol > CUT_SPEECH_DB:
                bad_cuts.append({
                    "boundary": f"{a_num}->{b_num}", "cut": label,
                    "at_ms": cut, "at": fmt_ts(cut),
                    "outside_window_mean_db": vol,
                    # within ~3 dB of threshold = reverb tail / room noise,
                    # not clear evidence of clipped speech
                    "severity": "likely_speech" if vol > -32.0 else "marginal",
                })
    likely = [c for c in bad_cuts if c["severity"] == "likely_speech"]
    verdict = "PASS" if not overlaps and not likely else "FLAG"
    boundary_results.append({
        "surah": surah, "segments": len(segs),
        "gap_ms": {"min": min(gaps), "median": round(statistics.median(gaps)),
                   "max": max(gaps)} if gaps else None,
        "overlaps": overlaps,
        "cuts_in_speech": bad_cuts,
        "verdict": verdict,
    })
    print(f"  surah {surah:3d}: {len(segs)} segs, {len(overlaps)} overlaps, "
          f"{len(bad_cuts)} cuts-in-speech -> {verdict}")
report["check3_boundaries"] = boundary_results

# --- write reports -------------------------------------------------------
out_json = ROOT / "reports" / "audio-verification.json"
out_json.write_text(json.dumps(report, indent=1, ensure_ascii=False))
print(f"wrote {out_json.relative_to(ROOT)}")
