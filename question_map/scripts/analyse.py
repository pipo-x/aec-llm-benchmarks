"""Checks, groups (clusters), harness parts and points lost, from Jev's tags. Method fixed in ../DIMENSIONS.md.

  python question_map/scripts/flatten.py                      # tags_raw.jsonl from jev_raw.jsonl
  python question_map/scripts/analyse.py     # everything below

Writes question_map/results/: checks.json, clusters.json, capabilities.json, crosswalk.json, per_question.jsonl,
tables.txt. No model is called.

EXCLUDED DIMENSIONS: the pictures (Jev read text only), how each benchmark grades, and whether keys are right.
Points lost use a best-of ceiling (best published model per task family), so they are a floor on what a single
model loses."""

import json
import math
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.metrics import cohen_kappa_score, silhouette_score

BASE = Path(__file__).resolve().parents[1]  # the question_map folder
DATA, RES = BASE / "data", BASE / "results"
EV = ["printed_text", "table", "symbols", "geometry", "sheet_structure", "other_sheets", "external_document",
      "model_data", "outside_knowledge"]
OPS = ["read", "count", "enumerate", "measure", "arithmetic", "compare", "trace", "rule_check", "spatial_transform",
       "write"]
YES = 0.5
LINES: list[str] = []


def P(s: str = "") -> None:
    LINES.append(s)
    print(s)


def load(name: str) -> list[dict]:
    p = DATA / name
    if not p.exists() and (DATA / (name + ".gz")).exists():  # the published tag files are gzipped
        import gzip
        text = gzip.decompress((DATA / (name + ".gz")).read_bytes()).decode("utf-8")
    else:
        text = p.read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def input_group(inp: str) -> str:
    if inp.startswith("one drawing") or inp.startswith("drawing image"):
        return "one drawing image"
    if inp.startswith("drawing-set PDF"):
        return "drawing set (PDF)"
    if inp.startswith("one picture") or inp == "picture options":
        return "picture (plan/section/photo)"
    if inp.startswith("non-drawing document"):
        return "non-drawing document"
    if inp == "IFC model":
        return "IFC model"
    return "text only"


def capabilities(r: dict) -> list[str]:
    """The rules of DIMENSIONS.md section 3, unchanged."""
    ev = {k for k in EV if r[f"ev_{k}"] > YES}
    op = {k for k in OPS if r[f"op_{k}"] > YES}
    m, c = r["main_op"], []
    if "printed_text" in ev:
        c.append("TXT")
    if "table" in ev:
        c.append("TAB")
    if "symbols" in ev:
        c.append("DET")
    if ("symbols" in ev and m in ("count", "list_all")) or r["knowledge"] == "drafting_conventions":
        c.append("RULES")
    if "measure" in op or ("geometry" in ev and r["subject"] == "dimension"):
        c.append("MEAS")
    if "geometry" in ev and (m in ("compare_or_choose", "trace_connection") or r["subject"] == "location_layout"):
        c.append("LAYOUT")
    if m in ("count", "list_all") and r["item_load"] >= 1.5 and r["breadth"] not in ("pointed", "nothing_to_search"):
        c.append("ENUM")
    if "other_sheets" in ev or r["breadth"] == "several_sheets_or_documents" or \
            ("trace" in op and "sheet_structure" in ev):
        c.append("SET")
    if "arithmetic" in op or m == "calculate":
        c.append("CALC")
    if r["input"] == "IFC model" or "model_data" in ev:
        c.append("BIM")
    if "external_document" in ev or r["knowledge"] == "named_code_or_standard":
        c.append("DOCS")
    if r["knowledge"] == "technical" and "DOCS" not in c:
        c.append("KNOW")
    if "spatial_transform" in op:
        c.append("VIEW3D")
    if r["answerable"] is not None and r["answerable"] < YES:
        c.append("ABSTAIN")
    if r["answer_form"] == "code that edits a drawing":
        c.append("EDIT")
    if r["answer_form"] == "simulation model":
        c.append("SIM")
    return c


def problem_type(r: dict) -> str:
    """One problem type per question: main operation first, then evidence (DIMENSIONS.md section 8, post hoc)."""
    m, ig = r["main_op"], r["input_group"]
    ev = {k for k in EV if r[f"ev_{k}"] > YES}
    if ig == "IFC model":
        return "Query a BIM model"
    if r["answer_form"] == "code that edits a drawing":
        return "Edit a drawing by writing code"
    if r["answer_form"] == "simulation model":
        return "Write an energy simulation model"
    if ig == "text only" or m == "recall_knowledge":
        return "Recall domain knowledge"
    if m == "check_against_rule":
        return "Check against a code, spec or rule"
    if ig == "non-drawing document" and m in ("read_value", "list_all", "interpret_meaning"):
        return "Look up text in a rules document"
    if m in ("count", "list_all"):
        return "Count or list drawn symbols" if "symbols" in ev else "Count or list printed items or rows"
    if m == "measure" or ("geometry" in ev and r["subject"] == "dimension" and m in ("compare_or_choose", "calculate",
                                                                                     "yes_no_check")):
        return "Measure or compare sizes and distances off the drawing"
    if m == "transform_view":
        return "Match or transform views (2D-3D, drawing-photo)"
    if m == "trace_connection":
        return ("Trace references across sheets" if ("other_sheets" in ev or r["breadth"] == "several_sheets_or_documents")
                else "Trace a route or connection on one drawing")
    if m in ("compare_or_choose", "yes_no_check") and "geometry" in ev:
        return "Judge layout and spatial relations"
    if m in ("read_value", "yes_no_check", "compare_or_choose"):
        return "Read a value from a table or schedule" if "table" in ev else "Read printed text on the sheet"
    if m == "calculate":
        return "Calculate from values read off the sheet"
    if m == "interpret_meaning":
        return "Interpret notation, symbols or purpose"
    if m == "write_or_edit":
        return "Write a review or report on a drawing set"
    return "Other"


# ------------------------------------------------------------------------------------------------ checks
ORACLE = [  # DIMENSIONS.md section 6.1 (+ section 8 item 4), fixed before the full run
    ("AECV counting -> main op count", lambda r: r["benchmark"] == "AECV-Bench" and r["task"].startswith("object co"),
     lambda r: r["main_op"] == "count"),
    ("AECV counting -> symbols", lambda r: r["benchmark"] == "AECV-Bench" and r["task"].startswith("object co"),
     lambda r: r["ev_symbols"] > YES),
    ("ArchSIBench Navigation -> trace", lambda r: r["benchmark"] == "ArchSIBench" and r["task"].startswith("Navig"),
     lambda r: r["op_trace"] > YES),
    ("ArchSIBench Absolute_Distance -> measure", lambda r: r["task"] == "Reasoning/Absolute_Distance",
     lambda r: r["op_measure"] > YES),
    ("ArchSIBench Transformation -> spatial_transform",
     lambda r: r["benchmark"] == "ArchSIBench" and r["task"].startswith("Transf"),
     lambda r: r["op_spatial_transform"] > YES),
    ("IFC incomplete information -> answerable no", lambda r: r["task"] == "incomplete information",
     lambda r: r["answerable"] < YES),
    ("IFC-Bench -> model_data", lambda r: r["benchmark"] == "IFC-Bench", lambda r: r["ev_model_data"] > YES),
    ("DesignQA retrieval -> external_document", lambda r: r["task"] == "rule extraction: retrieval",
     lambda r: r["ev_external_document"] > YES),
    ("DesignQA retrieval -> main op read", lambda r: r["task"] == "rule extraction: retrieval",
     lambda r: r["main_op"] == "read_value"),
    ("DrafterBench -> main op write/edit", lambda r: r["benchmark"] == "DrafterBench",
     lambda r: r["main_op"] == "write_or_edit"),
    ("DrafterBench Error -> answerable no", lambda r: r["benchmark"] == "DrafterBench" and r["dfb"] == "Error",
     lambda r: r["answerable"] < YES),
    ("DrafterBench Complete -> answerable yes", lambda r: r["benchmark"] == "DrafterBench" and r["dfb"] == "Complete",
     lambda r: r["answerable"] > YES),
    ("AEC-Bench cross-reference -> trace or other_sheets",
     lambda r: r["benchmark"] == "AEC-Bench" and "cross-reference" in r["task"],
     lambda r: r["op_trace"] > YES or r["ev_other_sheets"] > YES),
    ("MechVQA Geometric Calculation -> arithmetic or measure", lambda r: r["task"] == "Reasoning/Geometric Calculation",
     lambda r: r["op_arithmetic"] > YES or r["op_measure"] > YES),
    ("BlueprintSymVL -> main op count", lambda r: r["benchmark"] == "BlueprintSymVL", lambda r: r["main_op"] == "count"),
    ("BlueprintSymVL -> symbols", lambda r: r["benchmark"] == "BlueprintSymVL", lambda r: r["ev_symbols"] > YES),
    ("CEQuest -> nothing to search", lambda r: r["benchmark"] == "CEQuest",
     lambda r: r["breadth"] == "nothing_to_search"),
    ("(old J8 v2) IFC incomplete information -> answerable no", lambda r: r["task"] == "incomplete information",
     lambda r: r["answerable_v2"] < YES),
    ("(old J8 v2) DrafterBench Error -> answerable no",
     lambda r: r["benchmark"] == "DrafterBench" and r["dfb"] == "Error", lambda r: r["answerable_v2"] < YES),
    ("(old J8 v2) DrafterBench Complete -> answerable yes",
     lambda r: r["benchmark"] == "DrafterBench" and r["dfb"] == "Complete", lambda r: r["answerable_v2"] > YES),
]


def oracle_checks(rows: list[dict]) -> list[dict]:
    P("## Check 1: tags against the benchmarks' own labels (bar 85%)")
    out = []
    for name, sel, ok in ORACLE:
        s = [r for r in rows if sel(r)]
        if not s:
            raise SystemExit(f"oracle rule selects zero questions: {name}")
        k = sum(ok(r) for r in s)
        out.append({"rule": name, "n": len(s), "agree": k, "pct": round(100 * k / len(s), 1)})
        P(f"  {name:55} {k:5}/{len(s):<5} {100 * k / len(s):5.1f}%  {'ok' if k / len(s) >= 0.85 else 'BELOW BAR'}")
    return out


def blind_checks(rows: dict) -> dict:
    files = sorted(DATA.glob("blind_tags_*.jsonl"))
    blind = [x for f in files for x in load(f.name)]
    if not blind:
        P("## Check 2: blind second tagger: no file yet")
        return {}
    P(f"## Check 2: blind second tagger (a separate LLM agent, not a human), {len(blind)} questions")
    pairs = [(rows[(b["benchmark"], b["id"])], b) for b in blind if (b["benchmark"], b["id"]) in rows]
    out = {"n": len(pairs)}
    for k in ("main_op", "breadth", "knowledge", "subject", "discipline", "contractoros"):
        a = [j[k] for j, _ in pairs]
        b = [x[k] for _, x in pairs]
        out[k] = {"agree": round(sum(x == y for x, y in zip(a, b)) / len(a), 3), "kappa": round(cohen_kappa_score(a, b), 3)}
        P(f"  {k:14} agree {out[k]['agree']:.2f}  kappa {out[k]['kappa']:.2f}")
    for key in ("answerable", "answerable_v2"):
        a = [j[key] > YES for j, _ in pairs if j[key] is not None]
        b = [bool(x["answerable"]) for j, x in pairs if j[key] is not None]
        out[key] = {"agree": round(sum(x == y for x, y in zip(a, b)) / len(a), 3),
                    "kappa": round(cohen_kappa_score(a, b), 3), "blind_no": sum(not y for y in b),
                    "jev_no": sum(not x for x in a)}
        P(f"  {key:14} agree {out[key]['agree']:.2f}  kappa {out[key]['kappa']:.2f} "
          f"(no: blind {out[key]['blind_no']}, Jev {out[key]['jev_no']}; the blind tagger used the v2 wording)")
    for fam, keys, pre in (("ev", EV, "ev_"), ("ops", OPS, "op_")):
        for k in keys:
            a = [j[pre + k] > YES for j, _ in pairs]
            b = [k in x[fam] for _, x in pairs]
            kap = cohen_kappa_score(a, b) if len(set(a)) > 1 or len(set(b)) > 1 else float("nan")
            out[f"{pre}{k}"] = {"agree": round(sum(x == y for x, y in zip(a, b)) / len(a), 3), "kappa": round(kap, 3),
                                "jev_yes": sum(a), "blind_yes": sum(b)}
            P(f"  {pre + k:22} agree {out[pre + k]['agree']:.2f}  kappa {kap:5.2f}  yes: Jev {sum(a):3} blind {sum(b):3}")
    for k in ("item_load", "steps"):
        d = [abs(round(j[k]) - int(x[k])) for j, x in pairs]
        out[k] = {"exact": round(sum(v == 0 for v in d) / len(d), 3), "within_1": round(sum(v <= 1 for v in d) / len(d), 3)}
        P(f"  {k:14} exact {out[k]['exact']:.2f}  within one level {out[k]['within_1']:.2f}")
    return out


def reask_check(rows: dict) -> dict:
    p = DATA / "tags_reask.jsonl"
    if not p.exists():
        P("## Check 3: re-ask: not run yet")
        return {}
    re_ = load("tags_reask.jsonl")
    P(f"## Check 3: same question asked twice, {len(re_)} questions")
    out = {"n": len(re_)}
    for k in ("main_op", "breadth", "knowledge", "subject", "contractoros"):
        out[k] = round(sum(rows[(r["benchmark"], r["id"])][k] == r[k] for r in re_) / len(re_), 3)
    flips = [sum((rows[(r["benchmark"], r["id"])][f] > YES) != (r[f] > YES) for r in re_)
             for f in [f"ev_{k}" for k in EV] + [f"op_{k}" for k in OPS]]
    out["flag_flips_per_100_flags"] = round(100 * sum(flips) / (len(re_) * len(flips)), 2)
    P(f"  same choice: {out}")
    return out


# ------------------------------------------------------------------------------------------------ clustering
def profile(r: dict, cats: tuple) -> tuple:
    """(evidence flags, categorical values..., item-load bucket)."""
    ev = tuple(int(r[f"ev_{k}"] > YES) for k in EV)
    vals = []
    for c in cats:
        if c == "answerable":
            vals.append(-1 if r["answerable"] is None else int(r["answerable"] > YES))
        else:
            vals.append(r[c])
    return (ev, *vals, min(3, max(0, round(r["item_load"]))))


def gower(profs: list[tuple]) -> np.ndarray:
    """Gower distance, each feature group weighted equally; the evidence flags inside their group use Jaccard."""
    n, ncat = len(profs), len(profs[0]) - 2
    E = np.array([p[0] for p in profs], dtype=float)
    inter = E @ E.T
    cnt = E.sum(1)
    union = cnt[:, None] + cnt[None, :] - inter
    D = np.where(union > 0, 1 - inter / np.maximum(union, 1), 0.0)
    for i in range(1, ncat + 1):
        codes = {v: j for j, v in enumerate(sorted({str(p[i]) for p in profs}))}
        v = np.array([codes[str(p[i])] for p in profs])
        D += (v[:, None] != v[None, :]).astype(float)
    ld = np.array([p[-1] for p in profs], dtype=float)
    D += np.abs(ld[:, None] - ld[None, :]) / 3
    D /= ncat + 2
    np.fill_diagonal(D, 0)
    assert D.shape == (n, n)
    return D


def cluster(D: np.ndarray, k: int) -> np.ndarray:
    return fcluster(linkage(squareform(D, checks=False), method="average"), k, criterion="maxclust")


def grouping(name: str, rows: list[dict], cats: tuple, krange: range, pool: dict, bench_n: Counter,
             note: str) -> dict:
    """Cluster distinct profiles, pick k by silhouette, bootstrap stability, describe each group."""
    key = f"group_{name}"
    for r in rows:
        r["_p"] = profile(r, cats)
    profs = sorted({r["_p"] for r in rows}, key=str)
    if not profs:
        raise SystemExit(f"{name}: zero questions selected")
    pidx = {p: i for i, p in enumerate(profs)}
    P(f"\n## Grouping '{name}' ({note})\n{len(rows)} questions, {len(profs)} distinct profiles, features: "
      f"evidence flags + {', '.join(cats)} + item load")
    D = gower(profs)
    Z = linkage(squareform(D, checks=False), method="average")
    sil = {}
    for k in krange:
        lab = fcluster(Z, k, criterion="maxclust")
        if len(set(lab)) > 1:
            sil[k] = float(silhouette_score(D, lab, metric="precomputed"))
    P("silhouette by k: " + ", ".join(f"{k}:{v:.3f}" for k, v in sil.items()))
    k_best = max(sil, key=sil.get)
    close = sorted(k for k, v in sil.items() if v >= sil[k_best] - 0.01)
    P(f"best k {k_best} (silhouette {sil[k_best]:.3f}); within 0.01 of it: {close}")
    K = k_best
    lab = fcluster(Z, K, criterion="maxclust")
    for r in rows:
        r[key] = int(lab[pidx[r["_p"]]])
    rng = random.Random(20261107)
    per_b = defaultdict(list)
    for r in rows:
        per_b[r["benchmark"]].append(r["_p"])
    base_sets = defaultdict(set)
    for p_, l in zip(profs, lab):
        base_sets[int(l)].add(p_)
    jac = defaultdict(list)
    B = int(sys.argv[sys.argv.index("--boot") + 1]) if "--boot" in sys.argv else 200
    for _ in range(B):
        samp = {p_ for ps in per_b.values() for p_ in rng.choices(ps, k=len(ps))}
        sp = sorted(samp, key=str)
        if len(sp) < K:
            continue
        ix = [pidx[p_] for p_ in sp]
        sl = cluster(D[np.ix_(ix, ix)], K)
        sets = defaultdict(set)
        for p_, l in zip(sp, sl):
            sets[int(l)].add(p_)
        for c, bs in base_sets.items():
            bs2 = bs & samp
            if bs2:
                jac[c].append(max(len(bs2 & s_) / len(bs2 | s_) for s_ in sets.values()))
    stability = {c: round(st.median(v), 3) for c, v in jac.items()}
    groups = []
    for c in sorted({int(x) for x in lab}):
        rs = [r for r in rows if r[key] == c]
        wsize = sum(1 / bench_n[r["benchmark"]] for r in rs) * 100

        def top(k_, n=2):
            return [(v, round(m / len(rs), 2)) for v, m in Counter(r[k_] for r in rs).most_common(n)]
        ev_share = {k: round(sum(r[f"ev_{k}"] > YES for r in rs) / len(rs), 2) for k in EV}
        caps = Counter(cp for r in rs for cp in r["caps"])
        scored = [r for r in rs if r["best_score"] is not None]
        ex = rng.sample(rs, min(4, len(rs)))
        groups.append({
            "group": c, "n": len(rs), "benchmark_equal_size": round(wsize, 1),
            "benchmarks": dict(Counter(r["benchmark"] for r in rs).most_common()),
            "main_op": top("main_op"), "breadth": top("breadth"), "knowledge": top("knowledge"),
            "input": top("input_group"), "subject": top("subject"), "contractoros": top("contractoros", 3),
            "evidence_share": {k: v for k, v in ev_share.items() if v >= 0.2},
            "answerable_no_share": round(sum(r["answerable"] is not None and r["answerable"] < YES for r in rs)
                                         / len(rs), 2),
            "item_load_mean": round(st.mean(r["item_load"] for r in rs), 2),
            "steps_mean": round(st.mean(r["steps"] for r in rs), 2),
            "capabilities": {k: round(v / len(rs), 2) for k, v in caps.most_common() if v / len(rs) >= 0.2},
            "scored": len(scored),
            "mean_best_score": round(st.mean(r["best_score"] for r in scored), 1) if scored else None,
            "questions_lost": round(sum((100 - r["best_score"]) / 100 for r in scored), 1),
            "benchmark_points_lost": round(sum((100 - r["best_score"]) / bench_n[r["benchmark"]] for r in scored), 1),
            "togal_tool_mean": round(st.mean(r["togal_score"] for r in rs if r["togal_score"] is not None), 1)
            if any(r["togal_score"] is not None for r in rs) else None,
            "stability": stability.get(c),
            "examples": [{"benchmark": e["benchmark"], "task": e["task"],
                          "question": pool[(e["benchmark"], e["id"])]["state"]["question"][:220]} for e in ex]})
    groups.sort(key=lambda x: -x["benchmark_points_lost"])
    P(f"\n{K} groups, sorted by benchmark points lost (sum over benchmarks of the points that group costs)")
    for g in groups:
        P(f"\n[{g['group']}] n={g['n']} (equal-weight {g['benchmark_equal_size']}), stability {g['stability']}, "
          f"best-score mean {g['mean_best_score']} on {g['scored']}, lost {g['questions_lost']} q / "
          f"{g['benchmark_points_lost']} benchmark-points" + (f", Togal tool {g['togal_tool_mean']}"
                                                              if g["togal_tool_mean"] is not None else ""))
        P(f"   op {g['main_op']} breadth {g['breadth']} know {g['knowledge']}")
        P(f"   input {g['input']} subject {g['subject']} COS {g['contractoros']}")
        P(f"   evidence {g['evidence_share']} load {g['item_load_mean']} steps {g['steps_mean']} "
          f"unanswerable {g['answerable_no_share']}")
        P(f"   parts {g['capabilities']}")
        P(f"   benchmarks {g['benchmarks']}")
        for e in g["examples"]:
            P(f"     - [{e['benchmark']} | {e['task'][:30]}] {e['question'][:150]!r}")
    for r in rows:
        del r["_p"]
    res = {"name": name, "note": note, "k": K, "silhouette": sil, "close_k": close, "groups": groups}
    (RES / f"groups_{name}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return res


def main() -> int:
    RES.mkdir(parents=True, exist_ok=True)
    pool = {(r["benchmark"], r["id"]): r for r in load("pool.jsonl")}
    tags = load("tags_raw.jsonl")
    scores = {(r["benchmark"], r["id"]): r for r in load("question_scores.jsonl")}
    qsets = Counter(t["qset"] for t in tags)
    P(f"# Question map analysis\n{len(tags)} tagged of {len(pool)} pooled; question-set versions {dict(qsets)}")
    if len(qsets) != 1:
        raise SystemExit("mixed question wording in tags_raw.jsonl")
    dfb = {}
    for x in map(json.loads, (BASE.parent / "questions/DrafterBench.jsonl")
                 .read_text().splitlines()):
        dfb[x["id"]] = x["meta"]["Complete|Incomplete"]
    miss = {(x["benchmark"], x["id"]): x["answers"]["missing_flagged"]["noul"] for x in load("jev_missing_v3.jsonl")}
    if len(miss) != len(tags):
        raise SystemExit(f"missing_flagged answers for {len(miss)} of {len(tags)}")
    rows = []
    for t in tags:
        p = pool[(t["benchmark"], t["id"])]
        r = {**t, "answerable_v2": t["answerable"], "answerable": 1 - miss[(t["benchmark"], t["id"])],
             "tier": p["tier"], "input": p["input"], "input_group": input_group(p["input"]),
             "answer_form": p["answer_form"], "dfb": dfb.get(t["id"]) if t["benchmark"] == "DrafterBench" else None}
        if r["benchmark"] == "LLM-BEM-Engineer":
            r["answerable"] = r["answerable_v2"] = None  # no answer key (DIMENSIONS.md section 8, item 3)
        s = scores[(t["benchmark"], t["id"])]
        r["best_score"], r["togal_score"] = s["best_score"], s.get("togal_score")
        r["caps"] = capabilities(r)
        rows.append(r)
    byk = {(r["benchmark"], r["id"]): r for r in rows}
    bench_n = Counter(r["benchmark"] for r in rows)
    P("benchmarks: " + ", ".join(f"{b} {n}" for b, n in bench_n.most_common()))

    checks = {"oracle": oracle_checks(rows), "blind": blind_checks(byk), "reask": reask_check(byk)}
    unsure = Counter(r["benchmark"] for r in rows if r["unsure_flags"] >= 3)
    checks["unsure_3plus_flags"] = dict(unsure)
    P(f"questions with 3+ flags in the unsure band 0.3-0.7: {sum(unsure.values())} ({dict(unsure)})")
    (RES / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")

    # ---- groupings: the registered one, then the post-hoc drawing-only one (DIMENSIONS.md section 8)
    grouping("registered", rows, ("main_op", "breadth", "knowledge", "answerable", "input_group"), range(8, 41),
             pool, bench_n, "registered method, section 4")
    drawing = [r for r in rows if r["input_group"] in ("one drawing image", "drawing set (PDF)",
                                                        "picture (plan/section/photo)")
               or r["input"] == "non-drawing document + image"]
    grouping("drawing", drawing, ("main_op", "breadth", "knowledge", "answerable"), range(12, 41), pool,
             bench_n, "POST HOC: drawing-reading questions only, problem features only, input dropped")
    for r in rows:
        r["cluster"] = r.get("group_drawing")
        r["ptype"] = problem_type(r)

    # ---- problem types (the map the report leads with)
    P("\n## Problem types (rule over main operation + evidence; post hoc, see DIMENSIONS.md section 8)")
    cos_an = json.loads((BASE / "contractoros/analysis.json").read_text())
    pts = []
    for t, n in Counter(r["ptype"] for r in rows).most_common():
        rs = [r for r in rows if r["ptype"] == t]
        sc = [r for r in rs if r["best_score"] is not None]
        caps = Counter(c for r in rs for c in r["caps"])
        per_b = defaultdict(list)
        for r in sc:
            per_b[r["benchmark"]].append(r["best_score"])
        tg = [r["togal_score"] for r in rs if r["togal_score"] is not None]
        x = {"type": t, "n": n, "benchmarks": dict(Counter(r["benchmark"] for r in rs).most_common()),
             "n_benchmarks": len({r["benchmark"] for r in rs}),
             "tier_core": sum(r["tier"] == "core" for r in rs),
             "parts_core": [c for c, v in caps.most_common() if v / n >= 0.5],
             "parts_some": [c for c, v in caps.most_common() if 0.2 <= v / n < 0.5],
             "contractoros": [(c, round(v / n, 2)) for c, v in Counter(r["contractoros"] for r in rs).most_common(3)],
             "scored": len(sc), "mean_best_score": round(st.mean(r["best_score"] for r in sc), 1) if sc else None,
             "best_by_benchmark": {b: round(st.mean(v), 1) for b, v in per_b.items()},
             "questions_lost": round(sum((100 - r["best_score"]) / 100 for r in sc), 1),
             "benchmark_points_lost": round(sum((100 - r["best_score"]) / bench_n[r["benchmark"]] for r in sc), 1),
             "missing_info_share": round(sum(r["answerable"] is not None and r["answerable"] < YES for r in rs) / n, 2),
             "item_load_mean": round(st.mean(r["item_load"] for r in rs), 2),
             "steps_mean": round(st.mean(r["steps"] for r in rs), 2),
             "togal_tool_mean": round(st.mean(tg), 1) if tg else None,
             "examples": [{"benchmark": e["benchmark"], "question": pool[(e["benchmark"], e["id"])]["state"]["question"]
                           [:200]} for e in random.Random(5).sample(rs, min(3, n))]}
        pts.append(x)
    pts.sort(key=lambda x: -x["benchmark_points_lost"])
    for x in pts:
        P(f"  {x['type'][:52]:52} n {x['n']:5} ({x['n_benchmarks']:2} bench, core {x['tier_core']:4}) best "
          f"{x['mean_best_score']} lost {x['benchmark_points_lost']:6} bp | parts {x['parts_core']} + {x['parts_some']}"
          f" | COS {x['contractoros'][:2]} | {dict(list(x['benchmarks'].items())[:4])}"
          + (f" | Togal tool {x['togal_tool_mean']}" if x["togal_tool_mean"] is not None else ""))
    dr = [r for r in rows if r.get("group_drawing") is not None]
    if dr:
        from sklearn.metrics import adjusted_rand_score
        ari = adjusted_rand_score([r["ptype"] for r in dr], [r["group_drawing"] for r in dr])
        P(f"  agreement of problem types with the post-hoc drawing clustering (adjusted Rand): {ari:.2f}")
    (RES / "problem_types.json").write_text(json.dumps({"types": pts, "contractoros_categories": cos_an["categories"],
                                                        "contractoros_gain": cos_an["gain_by_category"]},
                                                       indent=1, ensure_ascii=False), encoding="utf-8")

    # ---- harness parts: reach and points lost
    P("\n## Harness parts: questions that need each, and the points lost on them")
    caps_out = {}
    allc = sorted({c for r in rows for c in r["caps"]})
    for cp in allc:
        rs = [r for r in rows if cp in r["caps"]]
        sc = [r for r in rs if r["best_score"] is not None]
        only = [r for r in sc if r["caps"] == [cp] or set(r["caps"]) <= {cp, "TXT"}]
        caps_out[cp] = {"n": len(rs), "benchmarks": dict(Counter(r["benchmark"] for r in rs).most_common()),
                        "scored": len(sc),
                        "mean_best_score": round(st.mean(r["best_score"] for r in sc), 1) if sc else None,
                        "questions_lost": round(sum((100 - r["best_score"]) / 100 for r in sc), 1),
                        "benchmark_points_lost": round(sum((100 - r["best_score"]) / bench_n[r["benchmark"]]
                                                           for r in sc), 1),
                        "core_tier_n": sum(r["tier"] == "core" for r in rs)}
    for cp, v in sorted(caps_out.items(), key=lambda x: -x[1]["benchmark_points_lost"]):
        P(f"  {cp:8} n {v['n']:5} (core {v['core_tier_n']:4}) mean best {v['mean_best_score']} "
          f"lost {v['questions_lost']:7} q, {v['benchmark_points_lost']:6} benchmark-points  "
          f"{list(v['benchmarks'])[:5]}")
    combos = Counter(tuple(sorted(r["caps"])) for r in rows if r["tier"] == "core")
    P("  most common part sets (core tier): " + "; ".join(f"{'+'.join(k) or '(none)'} {v}"
                                                          for k, v in combos.most_common(10)))
    (RES / "capabilities.json").write_text(json.dumps(caps_out, indent=1), encoding="utf-8")

    # ---- ContractorOS crosswalk (section 5)
    P("\n## Crosswalk: Jev's ContractorOS category vs the dimensions here")
    expect = {"reading_the_sheet": lambda r: r["ev_printed_text"] > YES and r["main_op"] == "read_value",
              "schedules": lambda r: r["ev_table"] > YES and r["main_op"] == "read_value",
              "counting": lambda r: r["main_op"] == "count",
              "element_detail": lambda r: r["subject"] == "element_attribute",
              "scale_and_measurement": lambda r: r["ev_geometry"] > YES and (r["op_measure"] > YES
                                                                             or r["main_op"] == "measure"),
              "cross_referencing": lambda r: r["ev_other_sheets"] > YES or r["op_trace"] > YES,
              "scope": lambda r: r["subject"] == "scope_responsibility",
              "sheet_structure": lambda r: r["ev_sheet_structure"] > YES,
              "knowing_when_to_stop": lambda r: r["answerable"] is not None and r["answerable"] < YES}
    cos = json.loads((BASE / "contractoros/analysis.json").read_text())["categories"]
    names = {"reading_the_sheet": "Reading the sheet", "schedules": "Schedules", "counting": "Counting",
             "element_detail": "Element detail", "scale_and_measurement": "Scale and measurement",
             "cross_referencing": "Cross-referencing", "scope": "Scope", "sheet_structure": "Sheet structure",
             "knowing_when_to_stop": "Knowing when to stop"}
    cw = {}
    for k, fn in expect.items():
        rs = [r for r in rows if r["contractoros"] == k]
        if not rs:
            cw[k] = {"n": 0}
            P(f"  {k:24} n 0")
            continue
        cl = Counter(r["cluster"] for r in rs)
        cover, acc = 0, 0
        for _, v in cl.most_common():
            acc += v
            cover += 1
            if acc >= 0.8 * len(rs):
                break
        caps = Counter(c for r in rs for c in r["caps"])
        sc = [r for r in rs if r["best_score"] is not None]
        cw[k] = {"n": len(rs), "in_expected_cell": round(sum(fn(r) for r in rs) / len(rs), 2),
                 "groups_for_80pct": cover, "benchmarks": dict(Counter(r["benchmark"] for r in rs).most_common(6)),
                 "parts": {c: round(v / len(rs), 2) for c, v in caps.most_common(6)},
                 "symbols_share": round(sum(r["ev_symbols"] > YES for r in rs) / len(rs), 2),
                 "mean_best_score_public": round(st.mean(r["best_score"] for r in sc), 1) if sc else None,
                 "contractoros_raw_median": cos[names[k]]["raw_median"],
                 "contractoros_harness_median": cos[names[k]]["harness_median"]}
        P(f"  {k:24} n {len(rs):5} expected-cell {cw[k]['in_expected_cell']:.2f} groups-for-80% {cover:2} "
          f"symbols {cw[k]['symbols_share']:.2f} public best {cw[k]['mean_best_score_public']} | COS raw median "
          f"{cw[k]['contractoros_raw_median']} harness {cw[k]['contractoros_harness_median']} | parts {cw[k]['parts']}")
    none = sum(r["contractoros"] == "none_of_these" for r in rows)
    P(f"  none_of_these: {none} ({dict(Counter(r['benchmark'] for r in rows if r['contractoros'] == 'none_of_these').most_common(6))})")
    (RES / "crosswalk.json").write_text(json.dumps(cw, indent=1), encoding="utf-8")

    # ---- per benchmark: where its points go
    P("\n## Per benchmark: share of its lost points by drawing group (top 3; '-' = not a drawing question) and by part")
    for b in bench_n:
        sc = [r for r in rows if r["benchmark"] == b and r["best_score"] is not None]
        if not sc:
            P(f"  {b}: no published scores read")
            continue
        tot = sum(100 - r["best_score"] for r in sc)
        byc = Counter()
        for r in sc:
            byc[r["cluster"] if r["cluster"] is not None else "-"] += 100 - r["best_score"]
        byp = Counter()
        for r in sc:
            for c in r["caps"]:
                byp[c] += 100 - r["best_score"]
        P(f"  {b:16} lost {tot / len(sc):5.1f} pts of 100; groups " +
          ", ".join(f"[{c}] {100 * v / tot:.0f}%" for c, v in byc.most_common(3)) + "; parts " +
          ", ".join(f"{c} {100 * v / tot:.0f}%" for c, v in byp.most_common(5)))
    with (RES / "per_question.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            x = {k: v for k, v in r.items() if k != "profile"}
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    (RES / "tables.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
