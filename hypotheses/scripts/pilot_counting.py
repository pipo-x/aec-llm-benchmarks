"""Pilot test of the failure hypotheses on AECV-Bench use case 1: 120 floor plans, 5 classes counted, every
published model's answer (raw/AECV-Bench/results/benchmark_result_object_counting/*.csv, commit e6f93644e351).

  python hypotheses/scripts/pilot_counting.py

Writes hypotheses/pilot/counting.json and prints the tables SUMMARY.md quotes.

What it measures (each block names the hypothesis it can separate; see HYPOTHESES.md):
  T1  exact accuracy by class and by true count n                         H1 vs H4/H6
  T2  matched-n contrast: same n, different class                          H1 vs H4/H6
  T3  signed error: under / exact / over                                   H2
  T4  how the spread of the error grows with n (exponent beta)             H1/H2 vs H3-estimation vs H6
  T5  constant-guess baseline per class                                    H8
  T6  share of error variance due to the plan vs the model; consensus-wrong cells   H6 (and key errors)
  T7  plan-level error vs image pixels, holding n fixed                    H3
  T8  source group (the plan id prefix) vs accuracy                        confound check

EXCLUDED DIMENSIONS, stated so nobody reads more into this than it holds:
  - object size in pixels: no boxes exist for these plans; T7 uses whole-image pixels, a weak proxy, and the
    image each model actually saw was resized by its provider to an unknown size;
  - the operation: every question here is a SUM. Nothing in this file compares SUM with OR or lookup. That
    contrast is in pilot_qa.py (use case 2), under a different grader;
  - tools: no model here had a tool. Nothing here can speak to "tools help";
  - whether the key is right: T6 flags cells where most models agree on a different number; it does not
    adjudicate them.
"""

import csv
import glob
import json
import math
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parents[2]  # the repo root
RES = BASE / "raw/AECV-Bench/results/benchmark_result_object_counting"
IMG = BASE / "raw/AECV-Bench/images/uc1"
META = BASE / "raw/AECV-Bench/data/Use Case 1 - Object Counting/1 - Full Datasets"
OUT = BASE / "hypotheses/pilot/counting.json"
CLASSES = ["Door", "Window", "Space", "Bedroom", "Toilet"]
# How the AECV instruction defines each class (quoted in HYPOTHESES.md):
EVIDENCE = {"Door": "drawn symbol + leaf rules", "Window": "drawn symbol + grouping rules",
            "Space": "enclosed geometry, labelled or not", "Bedroom": "text label", "Toilet": "text label (list of words)"}
MIN_PLANS = 100  # a model must have answered at least this many plans to be included
BUCKETS = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 6), (7, 9), (10, 12), (13, 17), (18, 99)]


def image_size(plan: str) -> tuple[int, int]:
    """Pixel size of the plan's image, whatever its extension (png, jpg, jpeg are all present)."""
    hits = [p for p in IMG.glob(f"{plan}.*")]
    if len(hits) != 1:
        raise FileNotFoundError(f"{plan}: {len(hits)} image files")
    with Image.open(hits[0]) as im:
        return im.size


def bucket(n: int) -> str:
    for lo, hi in BUCKETS:
        if lo <= n <= hi:
            return f"{lo}" if lo == hi else f"{lo}-{hi}"
    raise ValueError(n)


def load():
    models, cells = [], []  # cell = (model, plan, class, n_true, pred or None)
    for f in sorted(RES.glob("*.csv")):
        rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        if len(rows) < MIN_PLANS:
            print(f"left out {f.stem}: {len(rows)} plans")
            continue
        models.append(f.stem)
        for r in rows:
            gt = json.loads(r["original"])
            try:
                pr = json.loads(r["extracted"] or "null")
            except json.JSONDecodeError:
                pr = None
            for c in CLASSES:
                v = pr.get(c) if isinstance(pr, dict) else None
                try:
                    v = int(v) if v is not None else None
                except (TypeError, ValueError):
                    v = None
                cells.append((f.stem, r["name"], c, int(gt[c]), v))
    return models, cells


def check_key_matches_metadata(cells) -> int:
    """The CSV 'original' must equal the dataset's metadata.json, or we are scoring against a different key."""
    seen = {(p, c): n for _, p, c, n, _ in cells}
    bad = 0
    for p in {p for p, _ in seen}:
        meta = json.loads((META / p / "metadata.json").read_text(encoding="utf-8-sig"))
        bad += sum(int(meta[c]) != seen[(p, c)] for c in CLASSES)
    return bad


def main() -> int:
    models, cells = load()
    plans = sorted({p for _, p, *_ in cells})
    print(f"models {len(models)}, plans {len(plans)}, cells {len(cells)}")
    if len(models) < 10 or len(plans) != 120:
        print("REFUSE: too few models or not 120 plans")
        return 2
    mismatched = check_key_matches_metadata(cells)
    print(f"key vs metadata.json mismatches: {mismatched}")
    none_preds = sum(v is None for *_, v in cells)
    print(f"cells with no usable prediction (scored wrong): {none_preds}")
    out: dict = {"models": models, "n_models": len(models), "n_plans": len(plans), "no_prediction_cells": none_preds,
                 "key_metadata_mismatch": mismatched}

    # T1: exact accuracy by class x bucket (pooled over models), with the number of plans in each cell
    t1 = {}
    for c in CLASSES:
        t1[c] = {}
        for lo, hi in BUCKETS:
            sel = [(p, v, n) for _, p, cc, n, v in cells if cc == c and lo <= n <= hi]
            if not sel:
                continue
            k = bucket(lo)
            t1[c][k] = {"plans": len({p for p, *_ in sel}), "acc": round(sum(v == n for _, v, n in sel) / len(sel), 3)}
    out["T1_acc_by_class_n"] = t1
    print("\nT1 exact accuracy, pooled over models (plans in bucket)")
    hdr = [bucket(lo) for lo, _ in BUCKETS]
    print(f"{'class':8} " + " ".join(f"{h:>11}" for h in hdr))
    for c in CLASSES:
        print(f"{c:8} " + " ".join(f"{t1[c][h]['acc']:.2f} ({t1[c][h]['plans']:>3})" if h in t1[c] else f"{'':>11}" for h in hdr))

    # T2: matched n. Same true count, different class. Per-model too, so one model cannot carry it.
    t2 = {}
    for n in (1, 2, 3, 4):
        row = {}
        for c in CLASSES:
            sel = [(m, v == nn) for m, _, cc, nn, v in cells if cc == c and nn == n]
            if len({1 for _ in sel}) and len(sel) >= len(models) * 3:  # at least 3 plans
                row[c] = {"plans": len(sel) // len(models), "acc": round(sum(h for _, h in sel) / len(sel), 3)}
        t2[n] = row
    # per model: door vs bedroom/toilet at n in 1..4, pooled over those n
    wins = 0
    per_model = {}
    for m in models:
        d = [v == n for mm, _, c, n, v in cells if mm == m and c == "Door" and 1 <= n <= 4]
        t = [v == n for mm, _, c, n, v in cells if mm == m and c in ("Bedroom", "Toilet") and 1 <= n <= 4]
        if d and t:
            per_model[m] = (round(sum(d) / len(d), 3), round(sum(t) / len(t), 3), len(d), len(t))
            wins += sum(t) / len(t) > sum(d) / len(d)
    out["T2_matched_n"] = t2
    out["T2_per_model_door_vs_label_n1to4"] = per_model
    out["T2_models_label_beats_door"] = f"{wins}/{len(per_model)}"
    print("\nT2 matched n: exact accuracy at the same true count (plans per cell)")
    for n, row in t2.items():
        print(f"  n={n}: " + "  ".join(f"{c} {v['acc']:.2f} ({v['plans']})" for c, v in row.items()))
    print(f"  models where label classes (bedroom, toilet) beat doors at n 1-4: {wins}/{len(per_model)}")
    dsupport = per_model and next(iter(per_model.values()))[2]
    print(f"  (door cells per model at n 1-4: {dsupport})")
    # T2b: the same plans. Plans with few doors may be unusual drawings, so compare classes on THOSE plans only,
    # and only where the label class also has 1-4 items: same drawing, same pixels, same n range.
    few = sorted({p for _, p, c, n, _ in cells if c == "Door" and 1 <= n <= 4})
    same = {}
    for c in CLASSES:
        sel = [v == n for _, p, cc, n, v in cells if p in few and cc == c and 1 <= n <= 4]
        if sel:
            same[c] = {"cells": len(sel), "acc": round(sum(sel) / len(sel), 3)}
    out["T2b_same_plans_few_doors"] = {"plans": len(few), "by_class": same}
    print(f"T2b on the {len(few)} plans with 1-4 doors, classes with 1-4 items there: "
          + "  ".join(f"{c} {v['acc']:.2f} ({v['cells']})" for c, v in same.items()))

    # T3: signed error
    t3 = {}
    for c in CLASSES:
        t3[c] = {}
        for lo, hi in [(0, 0), (1, 4), (5, 9), (10, 99)]:
            sel = [(v, n) for _, _, cc, n, v in cells if cc == c and lo <= n <= hi and v is not None]
            if len(sel) < 30:
                continue
            u = sum(v < n for v, n in sel) / len(sel)
            o = sum(v > n for v, n in sel) / len(sel)
            t3[c][f"{lo}-{hi}"] = {"cells": len(sel), "under": round(u, 3), "exact": round(1 - u - o, 3), "over": round(o, 3)}
    out["T3_signed"] = t3
    print("\nT3 under / exact / over, pooled over models")
    for c in CLASSES:
        print(f"  {c:8} " + "  ".join(f"n {k}: {v['under']:.2f}/{v['exact']:.2f}/{v['over']:.2f}" for k, v in t3[c].items()))

    # T3b: per model, fit answer = a + b * n. Dropping items only (H2) predicts a ~ 0 and b < 1 (answers are a
    # fixed fraction of the truth). Pulling answers toward a typical number (an estimate with a prior) predicts
    # a > 0 and b < 1: over-counts on small plans, under-counts on big ones, crossing at n* = a / (1 - b).
    t3b = {}
    fits = {}
    for c in ["Door", "Window", "Space"]:
        a_s, b_s = [], []
        for m in models:
            pts = [(n, v) for mm, _, cc, n, v in cells if mm == m and cc == c and v is not None]
            b, a = np.polyfit([p[0] for p in pts], [p[1] for p in pts], 1)
            a_s.append(float(a))
            b_s.append(float(b))
            fits[(m, c)] = (float(a), float(b))
        a_med, b_med = float(np.median(a_s)), float(np.median(b_s))
        # Robustness: an error in the KEY also flattens the slope (regression dilution). Refit without the plans
        # where >= 50% of models agree on one number that differs from the key (the probable key errors).
        sus = set()
        for p in plans:
            ans = [v for _, pp, cc, n, v in cells if pp == p and cc == c and v is not None]
            val, k = Counter(ans).most_common(1)[0]
            key_n = next(n for _, pp, cc, n, _ in cells if pp == p and cc == c)
            if val != key_n and k / len(ans) >= 0.5:
                sus.add(p)
        a2, b2 = [], []
        for m in models:
            pts = [(n, v) for mm, p, cc, n, v in cells if mm == m and cc == c and v is not None and p not in sus]
            b, a = np.polyfit([q[0] for q in pts], [q[1] for q in pts], 1)
            a2.append(float(a))
            b2.append(float(b))
        t3b[c] = {"intercept_median": round(a_med, 2), "slope_median": round(b_med, 2),
                  "without_consensus_wrong_plans": {"dropped": len(sus), "intercept_median": round(float(np.median(a2)), 2),
                                                    "slope_median": round(float(np.median(b2)), 2)},
                  "models_intercept_gt_0": sum(a > 0 for a in a_s), "models_slope_lt_1": sum(b < 1 for b in b_s),
                  "crossover_n_from_medians": round(a_med / (1 - b_med), 1) if b_med < 1 else None}
    out["T3b_linear_fit"] = t3b
    print("\nT3b answer = a + b * n, fitted per model (medians across models)")
    for c, v in t3b.items():
        print(f"  {c:8} a {v['intercept_median']:+.2f} (a>0 in {v['models_intercept_gt_0']}/{len(models)})  "
              f"b {v['slope_median']:.2f} (b<1 in {v['models_slope_lt_1']}/{len(models)})  over->under at n ~ {v['crossover_n_from_medians']}"
              f"  | without {v['without_consensus_wrong_plans']['dropped']} consensus-wrong plans: a {v['without_consensus_wrong_plans']['intercept_median']:+.2f} b {v['without_consensus_wrong_plans']['slope_median']:.2f}")

    # T4b: the same exponent as T4, on the residual after each model's own line (T3b) is removed, so a bias
    # that grows with n (b < 1) is not read as noise that grows with n.
    t4b = {}
    for c in ["Door", "Window", "Space"]:
        betas = []
        for m in models:
            a, b = fits[(m, c)]
            pts = []
            for lo, hi in [(1, 3), (4, 6), (7, 9), (10, 13), (14, 99)]:
                sel = [(n, v) for mm, _, cc, n, v in cells if mm == m and cc == c and lo <= n <= hi and v is not None]
                if len(sel) >= 8:
                    r = [v - (a + b * n) for n, v in sel]
                    sd = math.sqrt(sum(x * x for x in r) / len(r))
                    if sd > 0:
                        pts.append((math.log(st.mean(n for n, _ in sel)), math.log(sd)))
            if len(pts) >= 3:
                betas.append(float(np.polyfit([p[0] for p in pts], [p[1] for p in pts], 1)[0]))
        q = np.percentile(betas, [25, 50, 75])
        t4b[c] = {"models": len(betas), "beta_p25": round(q[0], 2), "beta_median": round(q[1], 2), "beta_p75": round(q[2], 2)}
    out["T4b_residual_growth_exponent"] = t4b

    # T4: how the spread of (pred - n) grows with n, within each model, then the median exponent.
    # beta ~ 0.5: independent per-item misses/extras (an enumeration that drops items);
    # beta ~ 1: error proportional to n (an estimate, not a count);
    # beta ~ 0: a fixed offset that does not grow (a definition applied differently: one door, one group).
    t4 = {}
    for c in ["Door", "Window", "Space"]:
        betas = []
        for m in models:
            pts = []
            for lo, hi in [(1, 3), (4, 6), (7, 9), (10, 13), (14, 99)]:
                e = [v - n for mm, _, cc, n, v in cells if mm == m and cc == c and lo <= n <= hi and v is not None]
                ns = [n for mm, _, cc, n, v in cells if mm == m and cc == c and lo <= n <= hi and v is not None]
                if len(e) >= 8:
                    rmse = math.sqrt(sum(x * x for x in e) / len(e))
                    if rmse > 0:
                        pts.append((math.log(st.mean(ns)), math.log(rmse)))
            if len(pts) >= 3:
                x, y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
                betas.append(float(np.polyfit(x, y, 1)[0]))
        if betas:
            q = np.percentile(betas, [25, 50, 75])
            t4[c] = {"models": len(betas), "beta_p25": round(q[0], 2), "beta_median": round(q[1], 2), "beta_p75": round(q[2], 2)}
    out["T4_error_growth_exponent"] = t4
    print("\nT4 RMS error ~ n^beta, fitted per model (median and quartiles across models)")
    for c, v in t4.items():
        print(f"  {c:8} beta median {v['beta_median']:.2f} (IQR {v['beta_p25']:.2f}-{v['beta_p75']:.2f}), {v['models']} models")
    print("T4b same, on the residual after each model's own line is removed")
    for c, v in t4b.items():
        print(f"  {c:8} beta median {v['beta_median']:.2f} (IQR {v['beta_p25']:.2f}-{v['beta_p75']:.2f}), {v['models']} models")

    # T5: constant guess. For each class, always answer the most common true count (leave-one-plan-out).
    keys = {(p, c): n for _, p, c, n, _ in cells}
    t5 = {}
    for c in CLASSES:
        vals = [keys[(p, c)] for p in plans]
        hits = 0
        for i, v in enumerate(vals):
            rest = vals[:i] + vals[i + 1:]
            hits += Counter(rest).most_common(1)[0][0] == v
        accs = [sum(v == n for mm, _, cc, n, v in cells if mm == m and cc == c) / len(plans) for m in models]
        t5[c] = {"constant_guess": round(hits / len(plans), 3), "mode": Counter(vals).most_common(1)[0],
                 "model_median": round(float(np.median(accs)), 3), "model_best": round(max(accs), 3),
                 "models_below_guess": sum(a <= hits / len(plans) for a in accs)}
    out["T5_constant_guess"] = t5
    print("\nT5 constant-guess baseline (always answer the most common key value)")
    for c, v in t5.items():
        print(f"  {c:8} guess {v['constant_guess']:.2f} (mode {v['mode'][0]}, {v['mode'][1]} plans) | "
              f"median model {v['model_median']:.2f} best {v['model_best']:.2f} | models at or below guess {v['models_below_guess']}/{len(models)}")

    # T6: where does the error live: in the plan or in the model? Two-way decomposition of signed error.
    t6 = {}
    for c in CLASSES:
        E = np.full((len(plans), len(models)), np.nan)
        for m_i, m in enumerate(models):
            for p_i, p in enumerate(plans):
                pass
        idx_p = {p: i for i, p in enumerate(plans)}
        idx_m = {m: i for i, m in enumerate(models)}
        for m, p, cc, n, v in cells:
            if cc == c and v is not None:
                E[idx_p[p], idx_m[m]] = v - n
        tot = np.nanvar(E)
        plan_means = np.nanmean(E, axis=1)
        model_means = np.nanmean(E, axis=0)
        # share of variance explained by plan means / model means (each alone)
        resid_p = E - plan_means[:, None]
        resid_m = E - model_means[None, :]
        share_plan = 1 - np.nanvar(resid_p) / tot if tot > 0 else float("nan")
        share_model = 1 - np.nanvar(resid_m) / tot if tot > 0 else float("nan")
        # consensus-wrong cells: most common answer across models differs from the key and is given by >= 50%
        cons = []
        for p in plans:
            answers = [v for m, pp, cc, n, v in cells if pp == p and cc == c and v is not None]
            if not answers:
                continue
            val, k = Counter(answers).most_common(1)[0]
            if val != keys[(p, c)] and k / len(answers) >= 0.5:
                cons.append({"plan": p, "key": keys[(p, c)], "consensus": val, "share": round(k / len(answers), 2)})
        t6[c] = {"var_share_plan": round(float(share_plan), 3), "var_share_model": round(float(share_model), 3),
                 "consensus_wrong_plans": len(cons), "consensus_wrong": cons}
    out["T6_plan_vs_model"] = t6
    print("\nT6 share of signed-error variance explained by the plan alone / the model alone; plans where >=50% of models agree on one wrong number")
    for c, v in t6.items():
        ex = ", ".join(f"{x['plan']} key {x['key']} vs {x['consensus']} ({x['share']:.0%})" for x in v["consensus_wrong"][:4])
        print(f"  {c:8} plan {v['var_share_plan']:.2f}  model {v['var_share_model']:.2f}  consensus-wrong plans {v['consensus_wrong_plans']}  e.g. {ex}")

    # T7: image pixels vs accuracy, holding n roughly fixed (door and window only; they are the symbol classes)
    sizes = {p: image_size(p) for p in plans}
    mp = {p: sizes[p][0] * sizes[p][1] / 1e6 for p in plans}
    longest = {p: max(sizes[p]) for p in plans}
    out["image_megapixels"] = {"min": round(min(mp.values()), 2), "median": round(st.median(mp.values()), 2), "max": round(max(mp.values()), 2)}
    out["image_long_side_px"] = {"min": min(longest.values()), "median": st.median(longest.values()), "max": max(longest.values())}
    t7 = {}
    for c in ["Door", "Window", "Space"]:
        rows = []
        for p in plans:
            hits = [v == n for m, pp, cc, n, v in cells if pp == p and cc == c]
            rows.append((keys[(p, c)], mp[p], sum(hits) / len(hits), longest[p]))
        # partial association: within n buckets, compare plans above / below the bucket's median megapixels
        diffs, support = [], 0
        for lo, hi in [(1, 4), (5, 8), (9, 12), (13, 99)]:
            sub = [r for r in rows if lo <= r[0] <= hi]
            if len(sub) < 8:
                continue
            med = st.median(r[1] for r in sub)
            big = [r[2] for r in sub if r[1] > med]
            small = [r[2] for r in sub if r[1] <= med]
            if big and small:
                diffs.append((f"{lo}-{hi}", len(sub), round(st.mean(big), 3), round(st.mean(small), 3)))
                support += len(sub)
        # Spearman of plan accuracy with megapixels, and with n, and with megapixels per item
        from scipy.stats import spearmanr
        acc = [r[2] for r in rows]
        r_mp = spearmanr([r[1] for r in rows], acc)
        r_n = spearmanr([r[0] for r in rows], acc)
        r_ppi = spearmanr([r[1] / max(r[0], 1) for r in rows], acc)
        t7[c] = {"within_n_bigger_vs_smaller_images": diffs, "plans_used": support,
                 "spearman_acc_megapixels": [round(r_mp.statistic, 3), round(r_mp.pvalue, 4)],
                 "spearman_acc_n": [round(r_n.statistic, 3), round(r_n.pvalue, 4)],
                 "spearman_acc_megapixels_per_item": [round(r_ppi.statistic, 3), round(r_ppi.pvalue, 4)]}
    out["T7_pixels"] = t7
    print(f"\nT7 image size: megapixels {out['image_megapixels']}, long side px {out['image_long_side_px']}")
    for c, v in t7.items():
        print(f"  {c:8} rho(acc, n) {v['spearman_acc_n']}  rho(acc, MP) {v['spearman_acc_megapixels']}  rho(acc, MP per item) {v['spearman_acc_megapixels_per_item']}")
        print(f"           within n bucket, bigger vs smaller image: {v['within_n_bigger_vs_smaller_images']}")

    # T8: source group (plan id prefix) -- a style/source confound for everything above
    t8 = {}
    grp = lambda p: p[:4]
    for g in sorted({grp(p) for p in plans}):
        gp = [p for p in plans if grp(p) == g]
        row = {"plans": len(gp), "mp_median": round(st.median(mp[p] for p in gp), 2)}
        for c in CLASSES:
            sel = [v == n for m, p, cc, n, v in cells if grp(p) == g and cc == c]
            row[c] = round(sum(sel) / len(sel), 3)
            row[c + "_n_median"] = st.median(keys[(p, c)] for p in gp)
        t8[g] = row
    out["T8_source_group"] = t8
    print("\nT8 by plan-id prefix (accuracy; median true n)")
    for g, r in t8.items():
        print(f"  {g} plans {r['plans']:3} MP {r['mp_median']:5}  " + "  ".join(f"{c[:4]} {r[c]:.2f} (n~{r[c + '_n_median']})" for c in CLASSES))

    # T9: is "accuracy falls with n" partly the metric? Exact match punishes a count of 20 more than a count of 2
    # at the same relative error. Compare exact, within +-1, and the median |log2(answer / truth)| by n bucket.
    t9 = {}
    for c in ["Door", "Window", "Space"]:
        t9[c] = {}
        for lo, hi in [(1, 4), (5, 8), (9, 12), (13, 99)]:
            sel = [(n, v) for _, _, cc, n, v in cells if cc == c and lo <= n <= hi and v is not None and v > 0]
            if len(sel) < 30:
                continue
            t9[c][f"{lo}-{hi}"] = {"cells": len(sel), "exact": round(sum(v == n for n, v in sel) / len(sel), 3),
                                   "within_1": round(sum(abs(v - n) <= 1 for n, v in sel) / len(sel), 3),
                                   "median_abs_log2": round(float(np.median([abs(math.log2(v / n)) for n, v in sel])), 3)}
    out["T9_metric"] = t9
    print("\nT9 exact / within +-1 / median |log2 ratio| by true n (pooled over models)")
    for c, v in t9.items():
        print(f"  {c:8} " + "  ".join(f"n {k}: {d['exact']:.2f}/{d['within_1']:.2f}/{d['median_abs_log2']:.2f}" for k, d in v.items()))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(f"\nwrote {OUT.relative_to(BASE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
