"""Does a door/window counter (a detector, a tool, anything that is not a chat model) count AECV-Bench floor
plans better than the best vision-language model? Scores per-plan counts against the benchmark's answer key
and against every model's published answers on the same plans. No model is called.

  python harness/proofs/aecv_counts_score.py split
  python harness/proofs/aecv_counts_score.py cal   <counts.json> [<counts.json> ...]
  python harness/proofs/aecv_counts_score.py score <counts.json> [name]

`counts.json` is {"<plan id>": <doors + windows counted>, ...}, made by whatever is being tested.

Needs `python scripts/fetch.py AECV-Bench aecv-results` first (the answer keys and the models' CSVs).

Plans: the AECV-Bench counting plans outside the "5000" group, 85 of 120. The "5000" group is CubiCasa5k
(see aecv_leak_check.py and aecv_leak.json), which the detector tested here was trained on. Split seeded
20261107: 20 calibration plans, 65 evaluation plans.
  split   writes aecv_split.json;
  cal     prints the metrics of each counts file on the 20 calibration plans, so one setting can be chosen
          there (most exact counts, then lowest MAPE);
  score   scores one counts file on the 65 evaluation plans and writes aecv_counts_result_<name>.json. Read
          the evaluation plans once: a second read after changing the counter is tuning on the test.
The count is compared with the key's Door + Window. The models' Door + Window come from the result CSVs in
the AECV-Bench repo, same plans. The best model is picked after the fact on these same plans, which favours
the models.

This is the scoring half of the script that produced aecv_detector_result.json. The other half (cutting each
plan into tiles and running the detector) depended on private code and weights and is not included.

EXCLUDED DIMENSIONS: AECV's counting rules (each door leaf counts; adjacent windows are one group; French doors
are windows; closet sliders and garage doors are not counted) are NOT applied to the submitted counts, so part
of any gap is a rule gap, not a seeing gap; and door vs window is not scored separately (one total).
"""

from __future__ import annotations

import csv
import json
import random
import statistics as st
import sys
from collections import Counter
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[2]  # the repo root
META = BASE / "raw/AECV-Bench/data/Use Case 1 - Object Counting/1 - Full Datasets"
VLM = BASE / "raw/AECV-Bench/results/benchmark_result_object_counting"
OUTD = BASE / "harness/proofs"
SEED, N_CAL = 20261107, 20


def eligible() -> list[str]:
    plans = sorted(p.name for p in META.iterdir() if (p / "metadata.json").exists())
    keep = [p for p in plans if not p.startswith("5000")]
    if len(plans) != 120 or len(keep) != 85:
        raise SystemExit(f"expected 120 plans / 85 eligible, got {len(plans)} / {len(keep)}")
    leak = json.loads((OUTD / "aecv_leak.json").read_text())
    bad = [r["plan"] for r in leak["rows"] if r["cubicasa"] and r["plan"] in keep]
    if bad:
        raise SystemExit(f"CubiCasa matches among the eligible plans: {bad}")
    return keep


def key(plan: str) -> int:
    m = json.loads((META / plan / "metadata.json").read_text(encoding="utf-8-sig"))
    return int(m["Door"]) + int(m["Window"])


def cmd_split() -> int:
    keep = eligible()
    cal = sorted(random.Random(SEED).sample(keep, N_CAL))
    ev = sorted(set(keep) - set(cal))
    (OUTD / "aecv_split.json").write_text(json.dumps({"seed": SEED, "cal": cal, "eval": ev}, indent=1))
    print(f"cal {len(cal)}: {Counter(p[:4] for p in cal)}; eval {len(ev)}: {Counter(p[:4] for p in ev)}")
    return 0


def split(which: str) -> list[str]:
    return json.loads((OUTD / "aecv_split.json").read_text())[which]


def counts(path: Path, plans: list[str]) -> dict[str, int]:
    got = json.loads(path.read_text(encoding="utf-8"))
    missing = [p for p in plans if p not in got]
    if missing:
        raise SystemExit(f"{path.name}: no count for {len(missing)} of {len(plans)} plans, e.g. {missing[:3]}")
    return {p: int(got[p]) for p in plans}


def metrics(pred: dict[str, int], plans: list[str]) -> dict:
    e = [pred[p] - key(p) for p in plans]
    ape = [abs(pred[p] - key(p)) / key(p) for p in plans if key(p) > 0]
    return {"plans": len(plans), "exact": round(sum(x == 0 for x in e) / len(e), 3),
            "within_1": round(sum(abs(x) <= 1 for x in e) / len(e), 3),
            "mape": round(100 * st.mean(ape), 1), "median_abs_err": st.median(abs(x) for x in e),
            "mean_signed_err": round(st.mean(e), 2)}


def cmd_cal(paths: list[Path]) -> int:
    cal = split("cal")
    res = {p.name: metrics(counts(p, cal), cal) for p in paths}
    for name, m in res.items():
        print(f"cal {name}: {m}")
    best = sorted(res, key=lambda n: (-res[n]["exact"], res[n]["mape"], n))[0]
    print(f"best on the calibration plans: {best}")
    return 0


def vlm_dw(plans: list[str]) -> dict[str, dict[str, int | None]]:
    out = {}
    for f in sorted(VLM.glob("*.csv")):
        rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        if len(rows) < 100:
            continue
        got = {}
        for r in rows:
            try:
                p = json.loads(r["extracted"] or "null")
                got[r["name"]] = int(p["Door"]) + int(p["Window"]) if isinstance(p, dict) else None
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                got[r["name"]] = None
        out[f.stem] = {p: got.get(p) for p in plans}
    return out


def cmd_score(path: Path, name: str) -> int:
    ev = split("eval")
    mine = counts(path, ev)
    res = {"counter": name, "counter_metrics": metrics(mine, ev), "vlm": {}}
    vl = vlm_dw(ev)
    if not vl:
        raise SystemExit(f"no model CSVs under {VLM.relative_to(BASE)} - run: python scripts/fetch.py aecv-results")
    for m, pr in vl.items():
        ok = {p: (v if v is not None else -999) for p, v in pr.items()}  # an unusable answer is scored wrong
        res["vlm"][m] = metrics(ok, ev)
    best = max(res["vlm"], key=lambda m: (res["vlm"][m]["exact"], -res["vlm"][m]["mape"]))
    # paired bootstrap over plans: the counter's exact rate minus the best model's
    rng = np.random.default_rng(SEED)
    a = np.array([mine[p] == key(p) for p in ev], float)
    b = np.array([(vl[best][p] if vl[best][p] is not None else -999) == key(p) for p in ev], float)
    diffs = [float((a[i] - b[i]).mean()) for i in (rng.integers(0, len(ev), len(ev)) for _ in range(10000))]
    res["best_vlm"] = best
    res["counter_minus_best_vlm_exact"] = [round(float((a - b).mean()), 3), round(float(np.percentile(diffs, 2.5)), 3),
                                           round(float(np.percentile(diffs, 97.5)), 3)]
    res["median_vlm"] = {k: round(float(np.median([v[k] for v in res["vlm"].values()])), 3) for k in ("exact", "within_1", "mape")}
    # aggregates only: the per-plan keys and answers stay out of the result file
    (OUTD / f"aecv_counts_result_{name}.json").write_text(json.dumps(res, indent=1))
    d = res["counter_minus_best_vlm_exact"]
    print(f"eval {len(ev)} plans")
    print(f"  {name}: {res['counter_metrics']}")
    print(f"  best model ({best}): {res['vlm'][best]}")
    print(f"  median of {len(res['vlm'])} models: {res['median_vlm']}")
    print(f"  {name} - best model, exact: {d[0]:+.3f} [95% {d[1]:+.3f}, {d[2]:+.3f}]")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "split":
        sys.exit(cmd_split())
    if cmd == "cal" and len(sys.argv) > 2:
        sys.exit(cmd_cal([Path(x) for x in sys.argv[2:]]))
    if cmd == "score" and len(sys.argv) > 2:
        sys.exit(cmd_score(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else Path(sys.argv[2]).stem))
    raise SystemExit("usage: split | cal <counts.json>... | score <counts.json> [name]")
