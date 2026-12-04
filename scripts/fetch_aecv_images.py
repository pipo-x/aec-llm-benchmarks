"""Download AECV-Bench's 141 drawing images (120 counting plans + 21 QA sheets) at the pinned commit, into
raw/AECV-Bench/images/<use_case>/<name>.png, so the pilot can read their pixel size. Download only.

  python scripts/fetch_aecv_images.py

The links in questions/AECV-Bench.jsonl point at `main`; this rewrites them to commit e6f93644e351 (the full hash is in SHA) so the
pixels match the result CSVs fetched by `fetch.py aecv-results`. Prints how many it fetched and exits 2 if
the number of distinct links is not 141.

EXCLUDED DIMENSION: whether `main` has since replaced an image (we read the commit, not main)."""

import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
SHA = "e6f93644e351cec11bbe02c4358ba8b3ccbae140"
OUT = BASE / "raw/AECV-Bench/images"


def main() -> int:
    links = set()
    for line in (BASE / "questions/AECV-Bench.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        for u in row.get("inputs") or []:
            links.add((row["meta"]["use_case"], u))
    if len(links) != 141:
        print(f"expected 141 distinct links, got {len(links)}")
        return 2
    got = skipped = 0
    for uc, url in sorted(links):
        pinned = url.replace("/AECV-Bench/main/", f"/AECV-Bench/{SHA}/")
        if pinned == url:
            print(f"could not pin {url}")
            return 2
        dest = OUT / f"uc{uc}" / url.rsplit("/", 1)[1]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 0:
            skipped += 1
            continue
        # curl, not urllib: some Python builds ship without a CA bundle
        subprocess.run(["curl", "-sSfL", "-m", "120", pinned, "-o", str(dest)], check=True)
        got += 1
    print(f"fetched {got}, already present {skipped}, total {got + skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
