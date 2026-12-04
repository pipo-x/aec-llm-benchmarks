"""Size each harness component against the benchmark questions, before building anything.

  python harness/size_components.py

Reads harness/families.csv (one row per task family: size, what the answer lives in, the operation, the best
published score, and the component that targets its bottleneck) and derives DrawingVQA's families from its own
per-question fields. For every component it reports:
  reach      - questions whose bottleneck it targets (as the first-choice fix), per benchmark;
  failures   - of those, how many the best published model still gets wrong: n x (100 - best) / 100;
  recovered  - failures x the component's fix rate, as a low-high range. The fix rates are NOT measured here:
               each one comes from a published ablation or an unpublished experiment of mine, named in COMPONENTS below;
  points     - recovered / benchmark size x 100: what the benchmark score would gain.
Writes harness/sizing.json and prints the tables harness/SUMMARY.md quotes.

EXCLUDED DIMENSIONS, so nobody reads more into this than it holds:
  - "best" is the best model PER FAMILY, often a different model per family. It is a best-of ceiling, so the
    headroom it leaves is the smallest honest one; a single model has more;
  - the fix rates are transferred from other benchmarks and settings. They are priors, not results. The
    proof step in SUMMARY.md exists to replace them with measured numbers;
  - families with no published score (DesignQA, DrafterBench, LLM-BEM, Circuit-VQA) count toward reach only;
  - a family is assigned one first-choice component (and at most one second). Real questions can need three.
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
FAM = BASE / "harness/families.csv"
OUT = BASE / "harness/sizing.json"

# fix rate = share of the remaining failures a working component removes. low/high and where the number comes from.
COMPONENTS = {
    "TAB":  ("table reader: a schedule/code table turned into rows and cells", 0.50, 0.95, "A",
             "AECBench Table 3: code-table questions 45->99 with an expert text rewrite (oracle), 45->73 with an automatic table-to-HTML step"),
    "DET":  ("symbol detector (CV) that lists each door/window/fixture; the count is computed, not guessed", 0.40, 0.80, "A",
             "own unpublished experiment (2026-11-03): YOLO doors+windows F1 0.79-0.83 vs best VLM ~0.36-0.46 lower; PIDQA: detector F1 0.998 + graph -> counting 0.995; TakeoffBench: orchestrated vision system doors/windows 88 vs 69"),
    "TXT":  ("text reader: PDF text layer or OCR, with positions", 0.30, 0.70, "A",
             "AEC-Bench: parsed layout text +32.2 on detail review, text-catchable callouts 100% vs visual 5%"),
    "SET":  ("sheet and reference graph: sheet index, callouts -> target sheets/details, spec sections", 0.20, 0.60, "A",
             "AEC-Bench H+ (parse + reference links): navigation +18.75, spec-drawing sync +20.8; cross-reference tasks ~0 (-2.4, -0.5)"),
    "ROOM": ("room graph: rooms (name, polygon, area), doors/openings, adjacency, as a queryable graph", 0.30, 0.70, "B",
             "PIDQA: spatial connections 0.975 once a graph holds them; ArchSIBench topological depth 64 (model) vs 93 (human); DrawingVQA: raw vector text without structure did not help ('disjointed lists')"),
    "MEAS": ("scale and measurement tool: scale bar/notes, dimension strings, lengths and areas from geometry", 0.30, 0.65, "B",
             "TakeoffBench (vendor paper): orchestrated system vs best general agent on measured trades, framing 82 vs 54, drywall 85 vs 56, concrete 72 vs 54"),
    "DEF":  ("definition resolver: counting rules + multilingual label glossary (makuuhuone = bedroom, PH = washroom)", 0.30, 0.80, "B",
             "PIDQA: schema + examples 0.127 -> 0.995 (all of it mapping words to the data's terms); the AECV key audit in hypotheses/: 10 of 17 disputed cells were definitions"),
    "REG":  ("sheet-region detector: where the title block, legend, notes, schedules are", 0.30, 0.70, "B",
             "a fine-tuned sheet-region detector exists (DocLayout-YOLO); no published ablation on 'where' questions"),
    "CALC": ("calculator / code sandbox for arithmetic and units", 0.20, 0.50, "B",
             "IFC-Bench: iterative code +61 points on computation vs one-shot; AECBench: calc tasks fail on multi-step computation"),
    "BIM":  ("IFC/BIM query layer: flattened properties and materials, list-completeness check", 0.20, 0.50, "C",
             "IFC-Bench authors' failure analysis: nested materials (42%) and exhaustive lists; no ablation"),
    "CODE": ("code and standards retrieval (RAG over clauses)", 0.15, 0.40, "C",
             "no AEC retrieval ablation read; AECBench says its creation failures are 'an application deficit', not missing knowledge"),
    "FT":   ("fine-tuning a vision model on drawings (spatial, localisation, judgement)", 0.20, 0.50, "B",
             "MechVQA: 4B fine-tune beats the best general model, item localisation 82 vs 64, assembly 84 vs 62; but in the same unpublished experiment VLM SFT/GRPO stayed far below a detector for finding doors/windows"),
    "ZOOM": ("crop/zoom search over the sheet", 0.05, 0.40, "B",
             "ZoomEye: single small object +12 to +28, counting +0.5 to +2.6; DrawingVQA: 25x fewer pixels costs only ~5 points"),
    "GUARD": ("precision guard: verify each claimed item / finding, calibrated abstention", 0.10, 0.30, "C",
              "no direct ablation; motivated by BlueprintSymVL (precision < recall) and AEC-Bench submittal over-generation"),
}

DRAWINGVQA_SCORES = {  # Gemini-2.5-pro, paper Table 2 columns
    "quantity takeoff": (41.7, "DET", "MEAS"), "table reading": (72.4, "TAB", ""), "compliance": (57.1, "CODE", ""),
    "dimensions & relationships": (67.7, "MEAS", "ZOOM"), "element identification": (56.8, "DET", "ZOOM"),
    "drawing language": (79.2, "TXT", "DEF"), "general / semantic": (75.0, "ZOOM", ""),
}


def drawingvqa_families():
    fam = defaultdict(int)
    for line in (BASE / "questions/DrawingVQA.jsonl").open(encoding="utf-8"):
        m = json.loads(line)["meta"]
        ce, cvs, ces = m.get("ce_field") or [], m.get("cv_subfield") or [], m.get("ce_subfield") or []
        if "qto" in ce:
            f = "quantity takeoff"
        elif "tabular" in cvs or "table_comprehension" in ces:
            f = "table reading"
        elif "compliance" in ce:
            f = "compliance"
        elif "dimensional_reasoning_and_relationship" in ce:
            f = "dimensions & relationships"
        elif "element_identification" in ce:
            f = "element identification"
        elif "language_identification" in ce:
            f = "drawing language"
        else:
            f = "general / semantic"
        fam[f] += 1
    rows = []
    for f, n in fam.items():
        best, fix, fix2 = DRAWINGVQA_SCORES[f]
        rows.append({"benchmark": "DrawingVQA", "family": f, "n": str(n), "best": str(best), "fix": fix, "fix2": fix2,
                     "best_source": "paper Table 2 Gemini-2.5-pro column", "evidence": "", "op": ""})
    return rows


def main() -> int:
    rows = list(csv.DictReader(FAM.open(encoding="utf-8")))
    rows += drawingvqa_families()
    bad = [r for r in rows if (r["fix"] and r["fix"] not in COMPONENTS) or (r.get("fix2") and r["fix2"] not in COMPONENTS)]
    if bad:
        print("REFUSE: unknown component in", [(r["benchmark"], r["family"], r["fix"], r.get("fix2")) for r in bad])
        return 2
    size = defaultdict(int)
    for r in rows:
        size[r["benchmark"]] += int(r["n"])
    print(f"families {len(rows)}, questions {sum(size.values())}, benchmarks {len(size)}")
    for b, n in sorted(size.items(), key=lambda kv: -kv[1]):
        print(f"  {b:18} {n:6}")

    # current best-of score per benchmark (only families with a score)
    cur = {}
    for b in size:
        sc = [(int(r["n"]), float(r["best"])) for r in rows if r["benchmark"] == b and r["best"]]
        if sc:
            cur[b] = round(sum(n * s for n, s in sc) / sum(n for n, _ in sc), 1)

    # per component: reach, failures, recovered, points per benchmark (first-choice assignment)
    comp = {}
    for c, (desc, lo, hi, grade, src) in COMPONENTS.items():
        per_b = {}
        for r in rows:
            if r["fix"] != c:
                continue
            b, n = r["benchmark"], int(r["n"])
            d = per_b.setdefault(b, {"families": [], "reach": 0, "failures": 0.0})
            d["families"].append(r["family"])
            d["reach"] += n
            if r["best"]:
                d["failures"] += n * (100 - float(r["best"])) / 100
        tot_fail = sum(d["failures"] for d in per_b.values())
        for b, d in per_b.items():
            d["failures"] = round(d["failures"], 1)
            d["points_low"] = round(d["failures"] * lo / size[b] * 100, 1)
            d["points_high"] = round(d["failures"] * hi / size[b] * 100, 1)
        comp[c] = {"what": desc, "fix_low": lo, "fix_high": hi, "evidence_grade": grade, "evidence": src,
                   "reach": sum(d["reach"] for d in per_b.values()), "failures": round(tot_fail, 1),
                   "recovered_low": round(tot_fail * lo, 1), "recovered_high": round(tot_fail * hi, 1),
                   "benchmarks": per_b}
    print("\ncomponent  grade  reach   failures  recovered(low-high)  biggest benchmark gains (points, low-high)")
    for c, d in sorted(comp.items(), key=lambda kv: -(kv[1]["recovered_low"] + kv[1]["recovered_high"])):
        top = sorted(d["benchmarks"].items(), key=lambda kv: -kv[1]["points_high"])[:3]
        print(f"  {c:6} {d['evidence_grade']:>4} {d['reach']:7} {d['failures']:9.1f}  {d['recovered_low']:7.1f} - {d['recovered_high']:7.1f}   "
              + "; ".join(f"{b} +{v['points_low']}-{v['points_high']}" for b, v in top))

    # per benchmark: what the best-of score could reach with every component stacked (first + second choice)
    stack = {}
    for b in size:
        sc = [r for r in rows if r["benchmark"] == b and r["best"]]
        if not sc:
            continue
        nb = sum(int(r["n"]) for r in sc)
        lo_gain = hi_gain = 0.0
        contrib = defaultdict(lambda: [0.0, 0.0])
        for r in sc:
            head = int(r["n"]) * (100 - float(r["best"])) / 100
            fl = [COMPONENTS[c][1] for c in (r["fix"], r.get("fix2")) if c]
            fh = [COMPONENTS[c][2] for c in (r["fix"], r.get("fix2")) if c]
            keep_lo = keep_hi = 1.0
            for f in fl:
                keep_lo *= 1 - f
            for f in fh:
                keep_hi *= 1 - f
            lo_gain += head * (1 - keep_lo)
            hi_gain += head * (1 - keep_hi)
            if r["fix"]:
                contrib[r["fix"]][0] += head * COMPONENTS[r["fix"]][1]
                contrib[r["fix"]][1] += head * COMPONENTS[r["fix"]][2]
        main_c = sorted(contrib.items(), key=lambda kv: -kv[1][1])[:3]
        stack[b] = {"best_of_now": cur[b], "scored_questions": nb, "with_all_low": round(cur[b] + lo_gain / nb * 100, 1),
                    "with_all_high": round(cur[b] + hi_gain / nb * 100, 1),
                    "main_components": [[c, round(v[0] / nb * 100, 1), round(v[1] / nb * 100, 1)] for c, v in main_c]}
    print("\nbenchmark: best-of score now -> with the components stacked (low - high); the three that matter most")
    for b, d in sorted(stack.items(), key=lambda kv: kv[1]["best_of_now"]):
        print(f"  {b:16} {d['best_of_now']:5.1f} -> {d['with_all_low']:5.1f} - {d['with_all_high']:5.1f}   "
              + ", ".join(f"{c} +{lo}-{hi}" for c, lo, hi in d["main_components"]))

    # the dimension view: questions by evidence x operation (scored and unscored), first-choice fix share
    ev = defaultdict(int)
    for r in rows:
        ev[r.get("evidence") or "(DrawingVQA mixed)"] += int(r["n"])
    print("\nquestions by where the answer lives:", dict(sorted(ev.items(), key=lambda kv: -kv[1])))

    OUT.write_text(json.dumps({"benchmarks": size, "best_of_now": cur, "components": comp, "stack": stack,
                               "evidence": ev}, indent=1, default=float))
    print(f"\nwrote {OUT.relative_to(BASE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
