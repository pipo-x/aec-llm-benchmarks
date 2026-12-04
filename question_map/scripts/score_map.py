"""Attach to every pooled question the best published score for it (0-100), so groups can show where points are lost.

  python question_map/scripts/score_map.py

Same "best-of" ceiling as ../harness/: the best published model on the question's task family, from
harness/families.csv, except where per-question scores exist for one fixed model:
- AECV-Bench QA (use case 2): gemini_31_pro's judged score on that question (the best model overall in families.csv);
- RedlineBench: the per-issue mean score (0 / 0.5 / 1 over its runs) of the model with the best mean net score;
- CLE: the best model's mean reward on that task family (models with answers on at least half the family's tasks).
DesignQA, DrafterBench and LLM-BEM-Engineer have no score read here: they get null, and every total says how many
questions were left out for that reason.

Writes question_map/data/question_scores.jsonl."""

import csv
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # the repo root
DATA = BASE / "question_map/data"
IFC = {"direct information retrieval": "direct retrieval", "computational aggregation": "aggregation",
       "geometric/spatial computation": "geometry", "incomplete information": "missing information"}
DVQA = {"quantity takeoff": 41.7, "table reading": 72.4, "compliance": 57.1, "dimensions & relationships": 67.7,
        "element identification": 56.8, "drawing language": 79.2, "general / semantic": 75.0}  # paper Table 2


def dvqa_family(m: dict) -> str:  # same rule as harness/size_components.py drawingvqa_families()
    ce, cvs, ces = m.get("ce_field") or [], m.get("cv_subfield") or [], m.get("ce_subfield") or []
    if "qto" in ce:
        return "quantity takeoff"
    if "tabular" in cvs or "table_comprehension" in ces:
        return "table reading"
    if "compliance" in ce:
        return "compliance"
    if "dimensional_reasoning_and_relationship" in ce:
        return "dimensions & relationships"
    if "element_identification" in ce:
        return "element identification"
    if "language_identification" in ce:
        return "drawing language"
    return "general / semantic"


def main() -> int:
    fam = {(r["benchmark"], r["family"]): float(r["best"]) for r in csv.DictReader((BASE / "harness/families.csv").open())
           if r["best"]}
    aecv_count = st.mean(fam[("AECV counting", c)] for c in ("Door", "Window", "Space", "Bedroom", "Toilet"))
    j = BASE / "raw/AECV-Bench/results/results/qa_llm_judge_results/gemini_31_pro_evaluation_results.csv"
    aecv_qa = {f"qa/{r['image_id']}/{r['qa_id']}": float(r["score"]) * 100
               for r in csv.DictReader(j.open(encoding="utf-8-sig")) if r["score"].strip() not in ("", "nan")}
    # CLE
    # togal-ai is Togal's own purpose-built takeoff tool (graded "togal_platform"), i.e. a harness, not a general
    # model: it is kept out of the "best published model" baseline and reported on its own (togal_score).
    cle = defaultdict(lambda: defaultdict(list))
    answered = defaultdict(set)
    for r in csv.DictReader((DATA / "scores_CLE.csv").open(encoding="utf-8")):
        cle[r["family"]][r["model"]].append(float(r["reward"]))
        answered[r["family"]].add(r["id"])
    cle_best, togal = {}, {}
    for f, ms in cle.items():
        ok = {m: st.mean(v) * 100 for m, v in ms.items() if len(v) >= len(answered[f]) / 2 and m != "togal-ai"}
        if ok:
            m = max(ok, key=ok.get)
            cle_best[f] = (ok[m], m)
        if "togal-ai" in ms:
            togal[f] = st.mean(ms["togal-ai"]) * 100
    # RedlineBench
    runs = list(csv.DictReader((BASE / "raw/RedlineBench/2026-11-07/data/runs.csv").open(encoding="utf-8")))
    by_model = defaultdict(list)
    for r in runs:
        by_model[r["model_id"]].append(float(r["pct"]))
    rl_model = max(by_model, key=lambda m: st.mean(by_model[m]))
    rl = {r["id"]: float(r["mean_score"]) * 100 for r in csv.DictReader((DATA / "scores_RedlineBench.csv").open())
          if r["model"] == rl_model}

    raw_q = {}
    for p in (BASE / "questions").glob("*.jsonl"):
        for x in map(json.loads, p.read_text(encoding="utf-8").splitlines()):
            raw_q[(x["benchmark"], x["id"])] = x
    pool = [json.loads(x) for x in (DATA / "pool.jsonl").read_text(encoding="utf-8").splitlines()]
    out, missing = [], defaultdict(int)
    for r in pool:
        b, t, s, src = r["benchmark"], r["task"], None, ""
        if b == "AEC-Bench":
            s, src = fam.get((b, t.split("/")[1])), "families.csv"
        elif b in ("ArchSIBench", "MechVQA"):
            s, src = fam.get((b, t.split("/")[1])), "families.csv"
        elif b == "IFC-Bench":
            s, src = fam.get((b, IFC[t])), "families.csv"
        elif b == "CEQuest":
            s, src = fam[(b, "all (MC + true/false)")], "families.csv"
        elif b == "BlueprintSymVL":
            s, src = fam[(b, "count one symbol (one example given)")], "families.csv"
        elif b == "DrawingVQA":
            s, src = DVQA[dvqa_family(raw_q[(b, r["id"])]["meta"])], "paper Table 2, Gemini-2.5-pro"
        elif b == "AECV-Bench":
            if t.startswith("object counting"):
                s, src = aecv_count, "mean of the 5 class bests (families.csv)"
            else:
                s, src = aecv_qa.get(r["id"]), "gemini_31_pro judged score on this question"
        elif b == "CLE":
            f = raw_q[(b, r["id"])]["meta"]["family"]
            if f in cle_best and raw_q[(b, r["id"])]["id"] in answered[f]:
                s, src = cle_best[f][0], f"best general model's mean reward on family ({cle_best[f][1]})"
        elif b == "RedlineBench":
            s, src = rl.get(r["id"]), f"per-issue mean of the best model ({rl_model})"
        if s is None:
            missing[b] += 1
        tg = togal.get(raw_q[(b, r["id"])]["meta"]["family"]) if b == "CLE" else None
        out.append({"benchmark": b, "id": r["id"], "task": t, "best_score": s, "source": src, "togal_score": tg})
    (DATA / "question_scores.jsonl").write_text("".join(json.dumps(x) + "\n" for x in out), encoding="utf-8")
    print(f"{len(out)} questions; with a score {sum(x['best_score'] is not None for x in out)}; "
          f"without: {dict(missing)}")
    print(f"Togal tool on CLE families: { {f: round(v, 1) for f, v in togal.items()} }")
    print(f"AECV counting {aecv_count:.1f}; AECV QA questions scored {len(aecv_qa)}; CLE family bests "
          f"{ {f: round(v[0], 1) for f, v in cle_best.items()} }; RedlineBench model {rl_model} "
          f"(mean pct {st.mean(by_model[rl_model]):.1f}), issues scored {len(rl)}")
    return 0 if out else 2


if __name__ == "__main__":
    sys.exit(main())
