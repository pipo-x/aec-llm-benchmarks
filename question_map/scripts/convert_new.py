"""Convert the two benchmarks found on 2026-11-07 into the common question layout, plus their per-item model scores.

  python question_map/scripts/convert_new.py

- CLE (Togal.AI "Construction's Last Exam" v2, cle.togal.ai, answers data generated 2026-10-13; no licence stated,
  kept locally for analysis only): raw/CLE/2026-11-07/v2data.js -> questions/CLE.jsonl and
  question_map/data/scores_CLE.csv (task, model, reward 0-1, grading method).
- RedlineBench (Ben Feicht, CC BY 4.0, HF feichtb/redlinebench @ 1f22553e): raw/RedlineBench/2026-11-07/data ->
  questions/RedlineBench.jsonl (one item per seeded issue) and question_map/data/scores_RedlineBench.csv
  (issue, model, mean score over that model's runs, runs).

The JS file is parsed as JSON text, never executed."""

import csv
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # the repo root
RAW = BASE / "raw"
QDIR = BASE / "questions"
DATA = BASE / "question_map/data"
REDLINE_CATS = {"A": "schedule-to-drawing cross-reference errors", "B": "dimensional and geometric errors",
                "C": "spec-to-drawing conflicts", "D": "building envelope and building science",
                "E": "code and life safety", "F": "constructability", "G": "completeness and clarity"}


def cle() -> int:
    s = (RAW / "CLE/2026-11-07/v2data.js").read_text(encoding="utf-8")
    o = json.loads(s[s.index("{"): s.rstrip().rstrip(";").rindex("}") + 1])
    qs, sc = [], []
    for t in o["tasks"]:
        qs.append({"benchmark": "CLE", "id": t["id"], "task": f"{t['family']} / {t['scope']}",
                   "question": t["promptFull"], "instruction": None, "options": None, "answer": t["expectedShort"],
                   "inputs": ["construction drawing documents (PDF) in an agent workspace"], "language": "en",
                   "meta": {"family": t["family"], "scope": t["scope"], "difficulty": t["difficulty"],
                            "short_title": t["shortTitle"], "source": "cle.togal.ai v2 answers data 2026-10-13"}})
        for m, a in t["answers"].items():
            sc.append({"id": t["id"], "family": t["family"], "model": m, "reward": a["reward"], "method": a["method"]})
    (QDIR / "CLE.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in qs), encoding="utf-8")
    with (DATA / "scores_CLE.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "family", "model", "reward", "method"])
        w.writeheader()
        w.writerows(sc)
    print(f"CLE: {len(qs)} tasks, {len(sc)} scored answers, {len({x['model'] for x in sc})} models")
    return len(qs)


def redline() -> int:
    d = RAW / "RedlineBench/2026-11-07/data"
    issues = list(csv.DictReader((d / "issues.csv").open(encoding="utf-8")))
    runs = {r["run_id"] + "|" + r["model_id"]: r for r in csv.DictReader((d / "runs.csv").open(encoding="utf-8"))}
    per = defaultdict(list)
    for r in csv.DictReader((d / "issue_scores.csv").open(encoding="utf-8")):
        per[(r["issue_id"], r["model_id"])].append(float(r["score"]))
    qs = []
    for i in issues:
        qs.append({"benchmark": "RedlineBench", "id": i["id"],
                   "task": f"{i['cat']}: {REDLINE_CATS[i['cat']]}",
                   "question": "Review the residential drawing set and its specification for errors, inconsistencies, "
                               "omissions and coordination failures (a QA/QC review before issue). Is this seeded "
                               f"issue found and correctly described? Issue: {i['summary']}",
                   "instruction": None, "options": None, "answer": f"{i['summary']} (where: {i['loc']})",
                   "inputs": ["34-sheet residential drawing set PDF", "specification booklet PDF"], "language": "en",
                   "meta": {"category": i["cat"], "location": i["loc"],
                            "source": "HF feichtb/redlinebench @ 1f22553e (CC BY 4.0)"}})
    (QDIR / "RedlineBench.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in qs),
                                             encoding="utf-8")
    with (DATA / "scores_RedlineBench.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "model", "mean_score", "runs"])
        for (iid, m), v in sorted(per.items()):
            w.writerow([iid, m, round(st.mean(v), 3), len(v)])
    print(f"RedlineBench: {len(qs)} issues, {len(runs)} runs, {len({m for _, m in per})} models")
    return len(qs)


def main() -> int:
    a, b = cle(), redline()
    return 0 if a and b else 2


if __name__ == "__main__":
    sys.exit(main())
