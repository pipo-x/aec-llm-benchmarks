"""Fetch Circuit-VQA's counting questions (test split) from the Hugging Face re-upload IKENNA113/circuitvqa:
download its test.jsonl at a pinned revision and keep the counting rows (questions, answers, image file
names; no images).

  python fetch_circuitvqa_counts.py <out.jsonl>

The original release (CC BY-SA 3.0) is on Google Drive (github.com/rahcode7/Circuit-VQA ReadMe); this
re-upload has no licence of its own. (The datasets-server filter API was tried first and timed out at
offset 3,600 of 4,776.) Fails (exit 2) if no counting rows are found, or if the counts differ from the
datasets-server statistics for the same split (count 4,776, count-complex 170).

EXCLUDED DIMENSION: whether the re-upload matches the original release row for row."""

import collections
import json
import subprocess
import sys
from pathlib import Path

REV = "bcceb15dc1a24329c0b24d30ecbb5d1026023d74"
URL = f"https://huggingface.co/datasets/IKENNA113/circuitvqa/resolve/{REV}/test.jsonl"
EXPECT = {"count": 4776, "count-complex": 170}


def main() -> int:
    out = Path(sys.argv[1])
    raw = out.with_name("test.jsonl")
    # curl, not urllib: some Python builds ship without a CA bundle
    subprocess.run(["curl", "-sSL", "--retry", "3", "--max-time", "300", "-o", str(raw), URL], check=True)
    rows = [json.loads(x) for x in raw.read_text(encoding="utf-8").splitlines() if x.strip()]
    keep = [r for r in rows if r.get("qtype") in EXPECT]
    got = collections.Counter(r["qtype"] for r in keep)
    print(f"test.jsonl rows {len(rows)}; counting {dict(got)}")
    if not keep or dict(got) != EXPECT:
        print(f"expected {EXPECT}")
        return 2
    with out.open("w", encoding="utf-8") as f:
        for r in keep:
            f.write(json.dumps({k: r.get(k) for k in ("image", "question", "answer", "qtype", "symbol")},
                               ensure_ascii=False) + "\n")
    print(f"{out}: {len(keep)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
