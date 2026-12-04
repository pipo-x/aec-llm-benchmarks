"""Which AECV-Bench counting plans are CubiCasa5k images? (The detector scored in this folder was trained
on CubiCasa5k, so those plans cannot be used to test it.)

  python harness/proofs/aecv_leak_check.py <folder holding the CubiCasa5k download>

Compares a 16x16 difference hash of each of the 120 AECV plans with every CubiCasa5k F1_original.png
(5,000 plans; CubiCasa5k is CC BY-NC 4.0 and is not part of this repo). A plan within MAX_BITS of any
CubiCasa image is called CubiCasa. The plan written down before the run expected 85 non-CubiCasa plans;
this prints how many it actually finds, plus the plan-id prefixes of the matches, and writes
harness/proofs/aecv_leak.json.

EXCLUDED DIMENSION: a CubiCasa plan re-drawn, cropped hard, or re-scanned can escape a dHash match; and
FloorPlanCAD (the detector's other training source) is not checked here (CAD renders, not the raster house plans
AECV holds).
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parents[2]  # the repo root
AECV = BASE / "raw/AECV-Bench/images/uc1"
CC = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "raw/cubicasa5k"
OUT = BASE / "harness/proofs/aecv_leak.json"
HS = 16
MAX_BITS = 40  # of 256


def dhash(p: Path) -> np.ndarray:
    with Image.open(p) as im:
        g = im.convert("L").resize((HS + 1, HS), Image.Resampling.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    return (a[:, 1:] > a[:, :-1]).flatten()


def main() -> int:
    aecv = sorted(AECV.iterdir())
    cc = sorted(CC.rglob("F1_original.png"))
    print(f"AECV plans {len(aecv)}, CubiCasa5k originals {len(cc)}")
    if len(aecv) != 120 or len(cc) < 4900:
        print("REFUSE: unexpected counts")
        return 2
    A = np.stack([dhash(p) for p in aecv])
    best = np.full(len(aecv), 999)
    arg = [None] * len(aecv)
    for k, p in enumerate(cc):
        h = dhash(p)
        d = (A != h).sum(axis=1)
        better = d < best
        for i in np.where(better)[0]:
            best[i], arg[i] = int(d[i]), str(p.relative_to(CC))
        if k % 1000 == 0:
            print(f"  {k} CubiCasa images hashed", flush=True)
    rows = [{"plan": p.stem, "best_bits": int(b), "nearest": a, "cubicasa": bool(b <= MAX_BITS)}
            for p, b, a in zip(aecv, best, arg)]
    hits = [r for r in rows if r["cubicasa"]]
    from collections import Counter
    print(f"called CubiCasa (<= {MAX_BITS} bits): {len(hits)}; by prefix: {dict(Counter(r['plan'][:4] for r in hits))}")
    print(f"not CubiCasa: {len(rows) - len(hits)}; by prefix: {dict(Counter(r['plan'][:4] for r in rows if not r['cubicasa']))}")
    srt = sorted(r["best_bits"] for r in rows)
    print("nearest-distance distribution (bits):", srt[:5], "...", srt[30:40], "...", srt[-5:])
    OUT.write_text(json.dumps({"max_bits": MAX_BITS, "rows": rows}, indent=1))
    print(f"wrote {OUT.relative_to(BASE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
