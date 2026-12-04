"""AECV-Bench's published results, recomputed from the per-model CSVs in its repo: counting exact-match
accuracy per field (door, window, space, bedroom, toilet) and the QA judge's accuracy per model. This is
the bar a new method has to beat.

  python scripts/aecv_baselines.py [dir]     default: raw/AECV-Bench/results, as `fetch.py aecv-results` leaves it

The folder holds benchmark_result_object_counting/*.csv, and the judge CSVs in qa_llm_judge_results/ or in
results/qa_llm_judge_results/ (where the AECV-Bench repo keeps them).
Prints a table, best first, and writes analysis/aecv_baselines.json.

EXCLUDED DIMENSION: whether the repo's CSVs match the paper (they are the repo's latest runs)."""

import csv
import json
import sys
from pathlib import Path

FIELDS = ["Door", "Window", "Space", "Bedroom", "Toilet"]
OUT = Path(__file__).resolve().parents[1] / "analysis/aecv_baselines.json"


def main() -> int:
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT.parents[1] / "raw/AECV-Bench/results"
    judge = d / "qa_llm_judge_results"
    if not judge.exists():
        judge = d / "results/qa_llm_judge_results"
    count = {}
    for p in sorted((d / "benchmark_result_object_counting").glob("*.csv")):
        rows = list(csv.DictReader(p.open(encoding="utf-8-sig")))
        hits = {f: 0 for f in FIELDS}
        n = 0
        for r in rows:
            try:
                gt, pr = json.loads(r["original"]), json.loads(r["extracted"] or "{}")
            except json.JSONDecodeError:
                pr = {}
                gt = json.loads(r["original"])
            if not isinstance(pr, dict):
                pr = {}
            n += 1
            for f in FIELDS:
                hits[f] += int(str(pr.get(f)) == str(gt.get(f)))
        if n:
            count[p.stem] = {"plans": n, **{f: round(hits[f] / n, 3) for f in FIELDS},
                             "mean": round(sum(hits.values()) / (n * len(FIELDS)), 3)}
    qa = {}
    for p in sorted(judge.glob("*_evaluation_results.csv")):
        rows = list(csv.DictReader(p.open(encoding="utf-8-sig")))
        if not rows:
            continue
        key = next((k for k in rows[0] if k.lower() in ("is_correct", "correct", "judge_correct", "verdict", "score")), None)
        if key is None:
            qa[p.stem] = {"columns": list(rows[0])}
            continue
        # "score" is the judge's 0-1 mark per question; accuracy = its mean
        vals = [float(r[key]) for r in rows if str(r[key]).strip() not in ("", "nan")]
        qa[p.stem.removesuffix("_evaluation_results")] = {"questions": len(rows), "scored": len(vals),
                                                          "accuracy": round(sum(vals) / len(vals), 3) if vals else None}
    if not count:
        print("no counting CSVs read")
        return 2
    OUT.write_text(json.dumps({"counting": count, "qa": qa}, indent=1))
    print(f"counting: {len(count)} models")
    for m, v in sorted(count.items(), key=lambda kv: -kv[1]["mean"])[:12]:
        print(f"  {m:34} mean {v['mean']:.3f} | " + " ".join(f"{f[:4]} {v[f]:.2f}" for f in FIELDS))
    print(f"qa: {len(qa)} models")
    for m, v in sorted(qa.items(), key=lambda kv: -kv[1].get("accuracy", -1))[:10]:
        print(f"  {m:34} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
