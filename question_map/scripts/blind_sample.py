"""Draw the 300-question sample for the blind second tagger (DIMENSIONS.md section 6, check 2) and split it in two.

  python question_map/scripts/blind_sample.py

Writes data/blind_sample_{1,2}.jsonl: benchmark, id and the same state Jev saw. No Jev answer is in these files."""

import json
import random
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data"
PER = {"AECV-Bench": 40, "AEC-Bench": 25, "DrawingVQA": 25, "ArchSIBench": 45, "MechVQA": 20, "DesignQA": 30,
       "BlueprintSymVL": 15, "IFC-Bench": 35, "DrafterBench": 30, "CEQuest": 20, "LLM-BEM-Engineer": 15}


def main() -> int:
    pool = [json.loads(x) for x in (D / "pool.jsonl").read_text(encoding="utf-8").splitlines()]
    rng = random.Random(20261108)
    pick = []
    for b, n in PER.items():
        rs = [r for r in pool if r["benchmark"] == b]
        if len(rs) < n:
            print(f"only {len(rs)} for {b}")
            return 2
        pick += rng.sample(rs, n)
    rng.shuffle(pick)
    out = [{"benchmark": r["benchmark"], "id": r["id"], "state": r["state"]} for r in pick]
    for i, part in enumerate((out[:150], out[150:]), 1):
        (D / f"blind_sample_{i}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in part),
                                                   encoding="utf-8")
        print(f"part {i}: {len(part)}")
    return 0 if len(out) == 300 else 1


if __name__ == "__main__":
    sys.exit(main())
