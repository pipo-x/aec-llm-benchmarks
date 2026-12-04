"""How often do the drawing benchmarks' questions even mention a symbol or a legend?

  python scripts/legend_words.py

Counts, over the English questions of the six benchmarks that give the model a drawing, the questions whose
text holds the word "symbol(s)" and the word "legend(s)". The same two counts filled the audit page of this
review. Reads questions/<benchmark>.jsonl; a missing file is a failure.

EXCLUDED DIMENSION: the instruction around the question (AECV-Bench's counting rules mention symbols in all
120 counting rows) and the drawing itself (a sheet can carry a legend that no question names).
"""

import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
DRAWING = ["AECV-Bench", "AEC-Bench", "DrawingVQA", "ArchSIBench", "MechVQA", "DesignQA"]


def main() -> int:
    total = {"english_questions": 0, "symbol": 0, "legend": 0}
    for b in DRAWING:
        p = BASE / f"questions/{b}.jsonl"
        if not p.exists():
            print(f"missing {p.relative_to(BASE)}: run scripts/convert.py and scripts/convert_drawings.py first")
            return 2
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
        en = [r for r in rows if r["language"] == "en"]
        words = {"english_questions": len(en),
                 "symbol": sum(1 for r in en if re.search(r"\bsymbols?\b", r["question"], re.I)),
                 "legend": sum(1 for r in en if re.search(r"\blegends?\b", r["question"], re.I))}
        print(f"{b:12} {words}")
        for k, v in words.items():
            total[k] += v
    print(f"{'all':12} {total}")
    return 0 if total["english_questions"] else 2


if __name__ == "__main__":
    sys.exit(main())
