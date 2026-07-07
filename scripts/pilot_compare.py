#!/usr/bin/env python3
"""TEST_CASE.md pilot: ΔE color extraction + word-blob classification on the
rasterized Khalaf PDF pages (1, 562, 582), diffed against our derived layer.

Run inside the repo venv:  .venv/bin/python scripts/pilot_compare.py

Stage 1 (this script):
  - sample the five legend dot colors from each page footer (digital render →
    exact RGB; ΔE tolerance still applied for antialiasing)
  - mask page furniture (green frame, header, legend strip, footer URL)
  - find colored-ink pixels, group into word blobs (connected by proximity)
  - classify each blob by nearest legend color in Lab (CIE76 ΔE)
  - emit reports/pilot/blobs-<page>.json + annotated overlay PNGs
"""
import json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "reports/pilot"

PAGES = {1: "page-1-001.png", 562: "page-562-562.png", 582: "page-582-582.png"}

LEGEND_CLASSES = ["hafs_divergent", "idgham", "imalah", "sakt", "ishmam"]
# legend row order in the footer, right-to-left:
# purple (hafs-divergent) · dark blue (idgham) · red (imalah) ·
# light blue (sakt) · orange (ishmam)

def srgb_to_lab(rgb):
    """sRGB [0..255] -> CIELAB (D65). Vectorized, rgb shape (...,3)."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)

def find_legend_dots(img):
    """Locate the five legend dots: scan the bottom third for the y-band
    holding >=5 fat saturated x-clusters (the dots). Returns mean RGB per dot,
    right-to-left."""
    h, w, _ = img.shape
    bottom = img[int(h * 0.70):]
    r, g, b = (bottom[..., i].astype(int) for i in range(3))
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    colored = ((mx - mn) > 60) & (mx > 60)
    green = (g > r + 20) & (g > b + 20)              # frame
    colored &= ~green
    ys, xs = np.nonzero(colored)
    if len(xs) == 0:
        return None
    # y-bands separated by >25px gaps
    y_sorted = np.sort(np.unique(ys))
    bands, start = [], y_sorted[0]
    prev = y_sorted[0]
    for y in y_sorted[1:]:
        if y - prev > 25:
            bands.append((start, prev)); start = y
        prev = y
    bands.append((start, prev))
    for (b0, b1) in bands:
        sel = (ys >= b0) & (ys <= b1)
        bx, by = xs[sel], ys[sel]
        order = np.argsort(bx)
        bx_o, by_o = bx[order], by[order]
        clusters, cstart = [], 0
        for i in range(1, len(bx_o) + 1):
            if i == len(bx_o) or bx_o[i] - bx_o[i - 1] > 30:
                if i - cstart > 300:                 # fat disk, not text
                    px = bottom[by_o[cstart:i], bx_o[cstart:i]]
                    clusters.append((int(np.median(bx_o[cstart:i])),
                                     px.reshape(-1, 3).mean(axis=0)))
                cstart = i
        if len(clusters) == 5:
            clusters.sort(key=lambda c: -c[0])       # right-to-left
            return [c[1] for c in clusters]
    return None

def extract_blobs(img, legend_lab, page_no):
    """Colored-ink pixels in the text block -> word blobs -> classified."""
    h, w, _ = img.shape
    # text block: exclude frame margins, running header, legend + footer
    y0, y1 = int(h * 0.055), int(h * 0.855)
    x0, x1 = int(w * 0.10), int(w * 0.90)
    block = img[y0:y1, x0:x1]
    r, g, b = (block[..., i].astype(int) for i in range(3))
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat, dark = mx - mn, mx < 245
    colored = (sat > 50) & dark
    # kill the green frame remnants: green hue = g dominant over r and b
    green = (g > r + 20) & (g > b + 20)
    colored &= ~green
    ys, xs = np.nonzero(colored)
    if len(xs) == 0:
        return []
    lab_px = srgb_to_lab(block[ys, xs])

    # group pixels into blobs: sort by (line, x) using a coarse grid merge
    # simple union via sorted sweep on y then x proximity
    pts = np.stack([ys, xs], axis=1)
    order = np.lexsort((xs, ys))
    parent = np.arange(len(pts))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    # bucket grid for neighborhood merging
    cell = 12
    grid = {}
    for idx, (y, x) in enumerate(pts):
        grid.setdefault((y // cell, x // cell), []).append(idx)
    for (cy, cx), members in grid.items():
        for dy in (0, 1):
            for dx in (-1, 0, 1):
                other = grid.get((cy + dy, cx + dx))
                if other:
                    for i in members:
                        for j in other:
                            if abs(int(pts[i, 0]) - int(pts[j, 0])) <= cell and \
                               abs(int(pts[i, 1]) - int(pts[j, 1])) <= cell:
                                pi, pj = find(i), find(j)
                                if pi != pj:
                                    parent[pi] = pj

    groups = {}
    for idx in range(len(pts)):
        groups.setdefault(find(idx), []).append(idx)

    blobs = []
    for members in groups.values():
        if len(members) < 40:                        # antialiasing specks
            continue
        sel = np.array(members)
        yy, xx = pts[sel, 0], pts[sel, 1]
        lab_mean = lab_px[sel].mean(axis=0)
        d = np.linalg.norm(legend_lab - lab_mean, axis=1)
        cls = int(np.argmin(d))
        blobs.append({
            "x0": int(xx.min() + x0), "x1": int(xx.max() + x0),
            "y0": int(yy.min() + y0), "y1": int(yy.max() + y0),
            "pixels": len(members),
            "class": LEGEND_CLASSES[cls],
            "delta_e": round(float(d[cls]), 1),
            "rgb": [int(v) for v in np.asarray(
                np.round(np.mean([[0, 0, 0]]) if False else 0)).flatten()] if False
                else [int(v) for v in img[yy + y0, xx + x0].reshape(-1, 3).mean(axis=0)],
        })
    # merge blobs of same class on the same line whose x-ranges are close
    # (letters of one word split by harakat gaps)
    blobs.sort(key=lambda b: (b["y0"] // 60, -b["x1"]))
    merged = []
    for b in blobs:
        if merged:
            m = merged[-1]
            same_line = abs(((m["y0"] + m["y1"]) // 2) - ((b["y0"] + b["y1"]) // 2)) < 45
            gap = m["x0"] - b["x1"]                    # RTL: next blob is left
            if same_line and m["class"] == b["class"] and -20 <= gap <= 28:
                m["x0"] = min(m["x0"], b["x0"]); m["x1"] = max(m["x1"], b["x1"])
                m["y0"] = min(m["y0"], b["y0"]); m["y1"] = max(m["y1"], b["y1"])
                m["pixels"] += b["pixels"]
                continue
        merged.append(dict(b))
    return merged

def main():
    t0 = time.time()
    out = {}
    for page_no, fname in PAGES.items():
        img = np.asarray(Image.open(PILOT / fname).convert("RGB"))
        dots = find_legend_dots(img)
        if dots is None or len(dots) != 5:
            print(f"page {page_no}: legend detection FAILED "
                  f"({0 if dots is None else len(dots)} dots)"); sys.exit(1)
        legend_lab = srgb_to_lab(np.array(dots))
        blobs = extract_blobs(img, legend_lab, page_no)
        # reading order: line band (y), then right-to-left
        blobs.sort(key=lambda b: (round((b["y0"] + b["y1"]) / 2 / 90), -b["x1"]))
        out[page_no] = {
            "legend_rgb": [[int(v) for v in np.round(d)] for d in dots],
            "blobs": blobs,
        }
        # annotated overlay
        im = Image.open(PILOT / fname).convert("RGB")
        dr = ImageDraw.Draw(im)
        for i, b in enumerate(blobs):
            dr.rectangle([b["x0"] - 6, b["y0"] - 6, b["x1"] + 6, b["y1"] + 6],
                         outline=(200, 0, 200), width=4)
            dr.text((b["x0"], b["y0"] - 30), f'{i}:{b["class"][:4]}',
                    fill=(200, 0, 200))
        im.save(PILOT / f"overlay-{page_no}.png")
        print(f"page {page_no}: {len(blobs)} colored word blobs; "
              f"legend RGBs {[list(map(int, np.round(d))) for d in dots]}")
    (PILOT / "blobs.json").write_text(json.dumps(out, indent=1))
    print(f"runtime: {time.time()-t0:.1f}s for 3 pages "
          f"(projection: ~{(time.time()-t0)/3*604/60:.0f} min for 604)")

if __name__ == "__main__":
    main()
