"""
ASUS Infographic Splitter
Splits a tall product infographic (998xN) into roughly square pieces
by detecting blank-row gaps at two thresholds.

Usage:
    python split_infographic.py <image_path> [output_dir]
"""
import os, sys
from PIL import Image
import numpy as np


def split_infographic(img_path, output_dir=None):
    img = Image.open(img_path).convert("RGBA")
    w, h = img.size
    if output_dir is None:
        output_dir = os.path.dirname(img_path)
    base = os.path.splitext(os.path.basename(img_path))[0]
    if base.startswith("ASUS%20"):
        base = base.replace("ASUS%20", "")
    arr = np.array(img)

    # ── Two-tier blank detection ──
    strict_blank = set()
    loose_blank = set()
    for y in range(h):
        row = arr[y, :, :3]
        alpha = arr[y, :, 3]
        ns = np.sum(np.any(row < 230, axis=1))
        nl = np.sum(np.any(row < 200, axis=1))
        if ns < 30: strict_blank.add(y)
        if nl < 30: loose_blank.add(y)

    def collect_gaps(blank_set, min_gap=15):
        gaps = []
        in_gap = False
        gs = 0
        for y in range(h):
            if y in blank_set and not in_gap:
                gs = y
                in_gap = True
            elif y not in blank_set and in_gap:
                ge = y - 1
                if ge - gs >= min_gap:
                    gaps.append({"s": gs, "e": ge, "mid": (gs + ge) // 2})
                in_gap = False
        if in_gap and h - 1 - gs >= min_gap:
            gaps.append({"s": gs, "e": h - 1, "mid": (gs + h - 1) // 2})
        return gaps

    strict_gaps = collect_gaps(strict_blank, 15)
    loose_gaps = collect_gaps(loose_blank, 15)

    # ── Pass 1: cut at strict gaps >= 25px ──
    major_gaps = [g for g in strict_gaps if g["e"] - g["s"] >= 25]
    pass1 = []
    cs = 0
    for g in major_gaps:
        cp = g["mid"]
        if cp - cs >= 500:
            pass1.append((cs, cp - 1))
            cs = cp
    if h - 1 - cs >= 100:
        pass1.append((cs, h - 1))

    # ── Pass 2: refine segments > 1400px using loose gaps ──
    pass2 = []
    for s, e in pass1:
        if e - s + 1 <= 1400:
            pass2.append((s, e))
            continue
        inner = [g for g in loose_gaps if g["mid"] >= s + 50 and g["mid"] <= e - 50]
        if not inner:
            pass2.append((s, e))
            continue
        cuts = [g["mid"] for g in inner]
        pieces = []
        cs2 = s
        for cp in cuts:
            if 500 <= cp - cs2 <= 1200:
                pieces.append((cs2, cp - 1))
                cs2 = cp
        remainder = e - cs2 + 1
        if remainder >= 400:
            pieces.append((cs2, e))
        elif pieces:
            ps, pe = pieces[-1]
            pieces[-1] = (ps, e)
        else:
            pieces.append((s, e))
        for p in pieces:
            pass2.append(p)

    # ── Merge tiny pieces (< 350px) ──
    merged = [pass2[0]]
    for i in range(1, len(pass2)):
        ps, pe = merged[-1]
        cs2, ce = pass2[i]
        if ce - cs2 + 1 < 350:
            merged[-1] = (ps, ce)
        else:
            merged.append((cs2, ce))

    if merged[0][1] - merged[0][0] + 1 < 400 and len(merged) > 1:
        merged[1] = (merged[0][0], merged[1][1])
        merged.pop(0)
    if len(merged) > 1 and merged[-1][1] - merged[-1][0] + 1 < 400:
        merged[-2] = (merged[-2][0], merged[-1][1])
        merged.pop()

    # ── Save ──
    total_kb = 0
    max_r, min_r = 0, 1
    print(f"Segments: {len(merged)}")
    for i, (s, e) in enumerate(merged):
        seg_h = e - s + 1
        cropped = img.crop((0, s, w, e + 1))
        fname = f"{base}_detail_{i+1:02d}.png"
        fpath = os.path.join(output_dir, fname)
        cropped.save(fpath)
        kb = os.path.getsize(fpath) / 1024
        total_kb += kb
        ratio = seg_h / w
        max_r, min_r = max(max_r, ratio), min(min_r, ratio)
        print(f"  {fname}: {w}x{seg_h} ({kb:.0f} KB, r={ratio:.2f})")

    print(f"\nDone: {len(merged)} segs, {total_kb/1024:.1f} MB, aspect {min_r:.2f}-{max_r:.2f}")
    return len(merged)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python split_infographic.py <image_path> [output_dir]")
        sys.exit(1)
    img_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else None
    split_infographic(img_path, out_dir)
