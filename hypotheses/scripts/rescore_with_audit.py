"""Re-score AECV use case 1 bedroom and toilet counts after the key audit (hypotheses/pilot/key_audit.csv).

  python hypotheses/scripts/rescore_with_audit.py

Three scorings per class, median and best across the same 28 models as pilot_counting.py:
  original  - the benchmark's key;
  fixed     - the 4 cells the audit calls key_wrong replaced by corrected_key;
  either    - fixed, and on definition_clash cells both the key and the model consensus count as right
              (an upper bound: what the score would be if the definition were settled in the models' favour).

EXCLUDED DIMENSION: only the 17 disputed bedroom/toilet cells were audited. Door, window and space disputes
(18 cells) were not, and undisputed cells were not re-checked, so a key error that most models also made is
invisible here.
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[2]  # the repo root
RES = BASE / "raw/AECV-Bench/results/benchmark_result_object_counting"
AUDIT = BASE / "hypotheses/pilot/key_audit.csv"
OUT = BASE / "hypotheses/pilot/rescore_with_audit.json"


def main() -> int:
    audit = {(r["plan"], r["class"]): r for r in csv.DictReader(AUDIT.open(encoding="utf-8"))}
    if len(audit) != 17:
        print(f"REFUSE: expected 17 audited cells, got {len(audit)}")
        return 2
    counts = {}
    for v in ("key_wrong", "definition_clash", "models_wrong"):
        counts[v] = sum(r["verdict"] == v for r in audit.values())
    print("audit verdicts:", counts)
    out = {"verdicts": counts}
    for c in ("Bedroom", "Toilet"):
        res = {"original": [], "fixed": [], "either": []}
        changed = 0
        for f in sorted(RES.glob("*.csv")):
            rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
            if len(rows) < 100:
                continue
            hits = {k: 0 for k in res}
            for r in rows:
                key = int(json.loads(r["original"])[c])
                try:
                    p = json.loads(r["extracted"] or "null")
                    pred = int(p.get(c)) if isinstance(p, dict) and p.get(c) is not None else None
                except (json.JSONDecodeError, TypeError, ValueError):
                    pred = None
                a = audit.get((r["name"], c))
                fixed = int(a["corrected_key"]) if a and a["verdict"] == "key_wrong" else key
                ok_either = {fixed} | ({int(a["model_consensus"])} if a and a["verdict"] == "definition_clash" else set())
                hits["original"] += pred == key
                hits["fixed"] += pred == fixed
                hits["either"] += pred in ok_either
            for k in res:
                res[k].append(hits[k] / len(rows))
        out[c] = {k: {"median": round(float(np.median(v)), 3), "best": round(max(v), 3), "models": len(v)} for k, v in res.items()}
        print(f"{c:8} " + "  ".join(f"{k}: median {d['median']:.3f} best {d['best']:.3f}" for k, d in out[c].items()))
    OUT.write_text(json.dumps(out, indent=1))
    print(f"wrote {OUT.relative_to(BASE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
