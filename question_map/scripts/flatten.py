"""Flatten Jev's raw answers into one row per question (tags.jsonl), and optionally print some for reading.

  python question_map/scripts/flatten.py [raw file name, default jev_raw.jsonl] [--show N] [--bench NAME]

A flag is "yes" at p > 0.5; a flag with 0.3 < p < 0.7 is counted as unsure. Nothing is dropped."""

import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "data"
EV = ["printed_text", "table", "symbols", "geometry", "sheet_structure", "other_sheets", "external_document",
      "model_data", "outside_knowledge"]
OPS = ["read", "count", "enumerate", "measure", "arithmetic", "compare", "trace", "rule_check", "spatial_transform",
       "write"]
CHOICES = ["main_op", "breadth", "knowledge", "subject", "discipline", "contractoros"]


def flat(line: dict) -> dict:
    a = line["answers"]
    row = {"benchmark": line["benchmark"], "id": line["id"], "task": line["task"], "model": line["model"],
           "qset": line["qset"]}
    for k in EV:
        row[f"ev_{k}"] = a[f"ev_{k}"]["noul"]
    for k in OPS:
        row[f"op_{k}"] = a[f"op_{k}"]["noul"]
    row["answerable"] = a["answerable"]["noul"]
    for k in CHOICES:
        row[k] = a[k]["choice"]
        row[f"{k}_conf"] = a[k]["confidence"]
    for k in ("item_load", "steps"):
        row[k] = a[k]["score"]
        row[f"{k}_conf"] = a[k]["confidence"]
    nouls = [row[f"ev_{k}"] for k in EV] + [row[f"op_{k}"] for k in OPS] + [row["answerable"]]
    row["unsure_flags"] = sum(0.3 < p < 0.7 for p in nouls)
    return row


def main() -> int:
    args = sys.argv[1:]
    name = args[0] if args and not args[0].startswith("--") else "jev_raw.jsonl"
    lines = [json.loads(x) for x in (BASE / name).read_text(encoding="utf-8").splitlines()]
    rows = [flat(x) for x in lines]
    out = BASE / name.replace("jev_", "tags_")
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} rows -> {out.name}")
    if "--show" in args:
        n = int(args[args.index("--show") + 1])
        bench = args[args.index("--bench") + 1] if "--bench" in args else None
        pool = {(r["benchmark"], r["id"]): r for r in map(json.loads, (BASE / "pool.jsonl").read_text().splitlines())}
        pick = [r for r in rows if not bench or r["benchmark"] == bench]
        random.Random(3).shuffle(pick)
        for r in pick[:n]:
            q = pool[(r["benchmark"], r["id"])]["state"]["question"].replace("\n", " ")[:160]
            ev = ",".join(k for k in EV if r[f"ev_{k}"] > 0.5)
            op = ",".join(k for k in OPS if r[f"op_{k}"] > 0.5)
            print(f"[{r['benchmark']} | {r['task'][:28]}] {q}")
            print(f"    main={r['main_op']} breadth={r['breadth']} know={r['knowledge']} subj={r['subject']} "
                  f"COS={r['contractoros']} ans={r['answerable']:.2f} load={r['item_load']:.1f} steps={r['steps']:.1f}")
            print(f"    ev=[{ev}] ops=[{op}] unsure={r['unsure_flags']}")
    return 0 if rows else 2


if __name__ == "__main__":
    sys.exit(main())
