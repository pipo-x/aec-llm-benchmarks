"""Agreement between the two taggings of the 192 AECV use-case-2 questions: the first (hand, made with the
per-question scores visible: not blind) and the second (a separate agent, blind to scores and to the first
tags). Cohen's kappa per dimension, the confusion pairs, and every disagreement.

  python hypotheses/scripts/tag_agreement.py

EXCLUDED DIMENSION: agreement is not correctness. Two taggers can share a misreading; neither looked at every
sheet. Kappa says the tags are reproducible, not that they are right.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "pilot"
A = BASE / "qa_tags.csv"
B = BASE / "blind_tags.csv"


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main() -> int:
    a = {(r["image_id"], r["qa_id"]): r for r in csv.DictReader(A.open(encoding="utf-8"))}
    b = {(r["image_id"], r["qa_id"]): r for r in csv.DictReader(B.open(encoding="utf-8"))}
    if set(a) != set(b) or len(a) != 192:
        print(f"REFUSE: id sets differ or not 192 (a {len(a)}, b {len(b)}, only-a {len(set(a) - set(b))}, only-b {len(set(b) - set(a))})")
        return 2
    out = {}
    for dim in ["op_required", "evidence"]:
        pairs = [(a[k][dim].rstrip("?"), b[k][dim].strip()) for k in sorted(a)]
        po, k = kappa(pairs)
        conf = Counter((x, y) for x, y in pairs if x != y).most_common()
        out[dim] = {"agreement": round(po, 3), "kappa": round(k, 3), "disagreements": len([1 for x, y in pairs if x != y]),
                    "confusions": [[x, y, c] for (x, y), c in conf]}
        print(f"{dim}: agreement {po:.2f}, kappa {k:.2f}, {out[dim]['disagreements']} disagreements")
        for (x, y), c in conf:
            print(f"   first {x:9} blind {y:9} x{c}")
    # the true count is kept as a bucket ("<=4" or ">4") in both tag files, so no answer is stored
    nd = [(k, a[k]["n_bucket"], b[k]["n_bucket"]) for k in sorted(a)
          if (a[k]["n_bucket"] or b[k]["n_bucket"]) and a[k]["n_bucket"] != b[k]["n_bucket"]]
    out["n_disagreements"] = [[f"{k[0]}/{k[1]}", x, y] for k, x, y in nd]
    print(f"n bucket differs on {len(nd)}: " + ", ".join(f"{k[0][:12]}/{k[1]} {x or '-'} vs {y or '-'}" for k, x, y in nd[:12]))
    (BASE / "tag_agreement.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
