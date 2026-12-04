"""Pilot test on AECV-Bench use case 2: 192 questions on 21 drawing sheets, judged right/wrong by the
benchmark's own LLM judge for every published model (raw/AECV-Bench/results/results/qa_llm_judge_results).

  python hypotheses/scripts/pilot_qa.py

Joins hypotheses/pilot/qa_tags.csv (two schema dimensions tagged by hand: the operation the question
actually requires, and the kind of evidence the answer sits in; for count questions the true count is
kept only as a bucket, `n_bucket` = "<=4" or ">4", so the tag file holds no answers) and asks which dimension carries the
failures: the operation (H1: count/compare break, lookup survives) or the evidence (H3/H4: drawn symbols and
tables break, printed text survives), each holding the other fixed. Writes hypotheses/pilot/qa.json.

EXCLUDED DIMENSIONS:
  - the grader: an LLM judge scores free text, so "right" here is not the exact match of use case 1. Levels
    are not comparable across the two use cases; only contrasts inside this file are;
  - the tags were made from the question and answer text, not by looking at the sheets. Evidence tags marked
    with '?' are guesses (areas may or may not be printed) and a sensitivity run drops them;
  - 21 sheets, 192 questions: one sheet can carry a whole cell. The per-cell sheet count is printed;
  - no tool use: every model answered from the image alone.
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[2]  # the repo root
RES = BASE / "raw/AECV-Bench/results/results/qa_llm_judge_results"
TAGS = BASE / "hypotheses/pilot/qa_tags.csv"
OUT = BASE / "hypotheses/pilot/qa.json"
RNG = np.random.default_rng(20261107)


def load():
    scores = defaultdict(dict)  # (image, qa) -> model -> score
    meta = {}
    files = [f for f in sorted(RES.glob("*_evaluation_results.csv")) if not f.name.startswith("complete_")]
    for f in files:
        m = f.name.removesuffix("_evaluation_results.csv")
        for r in csv.DictReader(f.open(encoding="utf-8-sig")):
            k = (r["image_id"], r["qa_id"])
            if r["score"].strip() in ("", "nan"):
                continue
            scores[k][m] = float(r["score"])
            meta[k] = {"qa_type": r["qa_type"], "task": r["task"]}
    return files, scores, meta


def r2(y, X):
    X = np.column_stack([np.ones(len(y)), X]) if X.size else np.ones((len(y), 1))
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    return 1 - res.var() / y.var()


def dummies(vals):
    levels = sorted(set(vals))[1:]
    return np.array([[v == l for l in levels] for v in vals], dtype=float) if levels else np.zeros((len(vals), 0))


def main() -> int:
    files, scores, meta = load()
    tag_path = Path(sys.argv[1]) if len(sys.argv) > 1 else TAGS
    out_path = OUT if tag_path == TAGS else OUT.with_name(f"qa_{tag_path.stem}.json")
    print(f"tags: {tag_path.name}")
    tags = {(r["image_id"], r["qa_id"]): r for r in csv.DictReader(tag_path.open(encoding="utf-8"))}
    keys = sorted(scores)
    print(f"model files {len(files)}, questions with scores {len(keys)}, tagged {len(tags)}")
    missing = [k for k in keys if k not in tags]
    extra = [k for k in tags if k not in scores]
    if missing or extra or len(keys) != 192:
        print(f"REFUSE: untagged {missing[:5]} ({len(missing)}), tags without scores {extra[:5]} ({len(extra)})")
        return 2
    per_q = {k: float(np.mean(list(scores[k].values()))) for k in keys}
    n_models = sorted({len(v) for v in scores.values()})
    print(f"models per question: {n_models}")
    out = {"model_files": len(files), "models_per_question": n_models, "questions": len(keys)}

    def table(dim, sel=keys):
        g = defaultdict(list)
        for k in sel:
            g[tags[k][dim].rstrip("?")].append(k)
        return {v: {"questions": len(ks), "sheets": len({k[0] for k in ks}),
                    "acc": round(float(np.mean([per_q[k] for k in ks])), 3)} for v, ks in sorted(g.items())}

    out["by_op"] = table("op_required")
    out["by_evidence"] = table("evidence")
    print("\naccuracy by operation required (question mean over models; questions, sheets)")
    for v, d in sorted(out["by_op"].items(), key=lambda kv: -kv[1]["acc"]):
        print(f"  {v:9} {d['acc']:.2f}  ({d['questions']} q, {d['sheets']} sheets)")
    print("accuracy by evidence")
    for v, d in sorted(out["by_evidence"].items(), key=lambda kv: -kv[1]["acc"]):
        print(f"  {v:9} {d['acc']:.2f}  ({d['questions']} q, {d['sheets']} sheets)")

    # cross-tab
    cross = defaultdict(list)
    for k in keys:
        cross[(tags[k]["op_required"], tags[k]["evidence"].rstrip("?"))].append(per_q[k])
    out["op_x_evidence"] = {f"{o}|{e}": {"q": len(v), "acc": round(float(np.mean(v)), 3)} for (o, e), v in sorted(cross.items())}
    ops = ["lookup", "list", "where", "yesno", "relation", "compare", "count"]
    evs = ["text", "table", "geometry", "symbol", "knowledge"]
    print("\noperation x evidence (accuracy, questions)")
    print(f"  {'':9} " + " ".join(f"{e:>13}" for e in evs))
    for o in ops:
        print(f"  {o:9} " + " ".join(f"{np.mean(cross[(o, e)]):.2f} ({len(cross[(o, e)]):>3})".rjust(13) if cross.get((o, e)) else f"{'':>13}" for e in evs))

    # variance in question accuracy explained by each dimension, alone and on top of the other
    def fit(sel):
        y = np.array([per_q[k] for k in sel])
        O = dummies([tags[k]["op_required"] for k in sel])
        E = dummies([tags[k]["evidence"].rstrip("?") for k in sel])
        both = np.column_stack([O, E])
        return {"n": len(sel), "r2_op": round(r2(y, O), 3), "r2_evidence": round(r2(y, E), 3), "r2_both": round(r2(y, both), 3)}, y, O, E

    res, y, O, E = fit(keys)
    # permutation: shuffle one dimension inside each level of the other; how often does the shuffled
    # increment match the real one?
    def perm_increment(dim_shuffle, dim_keep, sel, reps=2000):
        y = np.array([per_q[k] for k in sel])
        keep = [tags[k][dim_keep].rstrip("?") for k in sel]
        shuf = [tags[k][dim_shuffle].rstrip("?") for k in sel]
        K = dummies(keep)
        real = r2(y, np.column_stack([K, dummies(shuf)])) - r2(y, K)
        blocks = defaultdict(list)
        for i, s in enumerate(keep):
            blocks[s].append(i)
        hits = 0
        for _ in range(reps):
            s2 = list(shuf)
            for idx in blocks.values():
                vals = [shuf[i] for i in idx]
                RNG.shuffle(vals)
                for i, v in zip(idx, vals):
                    s2[i] = v
            hits += (r2(y, np.column_stack([K, dummies(s2)])) - r2(y, K)) >= real - 1e-12
        return round(real, 3), round((hits + 1) / (reps + 1), 4)

    res["evidence_on_top_of_op"] = perm_increment("evidence", "op_required", keys)
    res["op_on_top_of_evidence"] = perm_increment("op_required", "evidence", keys)
    out["variance_explained"] = res
    print(f"\nshare of variance in question accuracy explained: op {res['r2_op']:.2f}, evidence {res['r2_evidence']:.2f}, both {res['r2_both']:.2f}")
    print(f"  evidence added to op: +{res['evidence_on_top_of_op'][0]:.2f} (permutation p {res['evidence_on_top_of_op'][1]})")
    print(f"  op added to evidence: +{res['op_on_top_of_evidence'][0]:.2f} (permutation p {res['op_on_top_of_evidence'][1]})")

    sure = [k for k in keys if not tags[k]["evidence"].endswith("?")]
    res2, *_ = fit(sure)
    res2["evidence_on_top_of_op"] = perm_increment("evidence", "op_required", sure)
    res2["op_on_top_of_evidence"] = perm_increment("op_required", "evidence", sure)
    out["variance_explained_without_guessed_tags"] = res2
    print(f"  without the {len(keys) - len(sure)} '?' tags: op {res2['r2_op']:.2f}, evidence {res2['r2_evidence']:.2f}, both {res2['r2_both']:.2f}; "
          f"evidence on top +{res2['evidence_on_top_of_op'][0]:.2f} p {res2['evidence_on_top_of_op'][1]}, op on top +{res2['op_on_top_of_evidence'][0]:.2f} p {res2['op_on_top_of_evidence'][1]}")

    # surface label vs required operation: AECV's own 'counting_qa' that are really lookups of a printed total
    surf = defaultdict(list)
    for k in keys:
        surf[(meta[k]["qa_type"], tags[k]["op_required"])].append(per_q[k])
    out["surface_vs_required"] = {f"{a}|{b}": {"q": len(v), "acc": round(float(np.mean(v)), 3)} for (a, b), v in sorted(surf.items())}
    print("\nAECV's own label vs the operation actually required (accuracy, questions)")
    for (a, b), v in sorted(surf.items()):
        print(f"  {a:14} -> {b:9} {np.mean(v):.2f} ({len(v)})")

    # counting questions: evidence and n
    cnt = [k for k in keys if tags[k]["op_required"] == "count"]
    if any(tags[k]["n_bucket"] not in ("<=4", ">4") for k in cnt):
        print("REFUSE: a count question has no n_bucket")
        return 2
    rows = sorted(((tags[k]["evidence"], tags[k]["n_bucket"], round(per_q[k], 2), meta[k]["task"]) for k in cnt), key=lambda r: (r[0], r[1]))
    out["count_questions"] = rows
    print("\ncount questions: evidence, true n, accuracy, task")
    byev = defaultdict(list)
    for e, n, a, t in rows:
        byev[e].append((n, a))
    for e, v in byev.items():
        small = [a for n, a in v if n == "<=4"]
        big = [a for n, a in v if n == ">4"]
        print(f"  {e:9} " + (f"n<=4: {np.mean(small):.2f} ({len(small)} q)" if small else "n<=4: none        ")
              + (f"   n>4: {np.mean(big):.2f} ({len(big)} q)" if big else "   n>4: none"))
    out["count_by_evidence_and_size"] = {e: {"n<=4": [round(float(np.mean([a for n, a in v if n == "<=4"])), 3) if any(n == "<=4" for n, _ in v) else None, sum(n == "<=4" for n, _ in v)],
                                             "n>4": [round(float(np.mean([a for n, a in v if n == ">4"])), 3) if any(n == ">4" for n, _ in v) else None, sum(n == ">4" for n, _ in v)]}
                                         for e, v in byev.items()}

    # two-option questions: the guess rate is 0.5
    two = [k for k in keys if tags[k]["choices"] == "2"]
    out["two_option_questions"] = {"q": len(two), "acc": round(float(np.mean([per_q[k] for k in two])), 3)}
    print(f"\ntwo-option questions (chance 0.50): {len(two)} q, accuracy {out['two_option_questions']['acc']:.2f}")

    out["tags_file"] = tag_path.name
    out_path.write_text(json.dumps(out, indent=1))
    print(f"\nwrote {out_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
