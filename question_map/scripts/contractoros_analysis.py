"""What ContractorOS's published scores say about which question types are hard and what a harness adds.

  python question_map/scripts/contractoros_analysis.py

Input: question_map/contractoros/contractoros.json (from parse_contractoros.py). Output: contractoros/analysis.json
and contractoros/tables.txt. No model is run.

EXCLUDED DIMENSION: the questions themselves (not published), run-to-run noise (one run per row; the page says
repeats move 1.1-5.4 points), and category n (3 to 34 answerable questions: one question in Scope is 16.7 points)."""

import json
import re
import statistics as st
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "contractoros"
BROKEN = {"GPT 6 Luna", "GPT 6.1 Terra"}  # harness runs the page says stopped early / produced (almost) nothing


def norm(m: str) -> str:
    return re.sub(r"[\s\-]+", " ", m.lower()).strip()


def main() -> int:
    d = json.loads((D / "contractoros.json").read_text(encoding="utf-8"))
    dq = d["drawing_qa"]
    cats = [c["category"] for c in dq["categories"]]
    raw = {norm(r["model"]): r for r in dq["raw"]}
    lines, out = [], {"categories": {}, "pairs": [], "takeoff": {}, "cm": {}}

    def P(s: str = "") -> None:
        lines.append(s)
        print(s)

    def catpct(r: dict, c: str) -> float:
        return next(x["pct"] for x in r["categories"] if x["category"] == c)

    def catn(r: dict, c: str) -> int:
        return next(x["n"] for x in r["categories"] if x["category"] == c)

    # ---- 1. which categories are hard, alone and in a harness
    P("## Drawing Q&A: score by category (answerable questions only)")
    P(f"{'category':24} {'n':>3} {'raw median':>10} {'raw best':>8} {'harness median':>14} {'harness best':>12}")
    hs = [h for h in dq["harness"] if norm(h["model"]) not in {norm(b) for b in BROKEN}
          or not h["harness"].startswith("ChatGPT")]
    hs_ok = [h for h in dq["harness"] if not (h["harness"] == "ChatGPT Work" and h["model"].replace("-", " ") in BROKEN)]
    for c in cats:
        rv = [catpct(r, c) for r in dq["raw"]]
        hv = [catpct(h, c) for h in hs_ok]
        n = catn(dq["raw"][0], c)
        out["categories"][c] = {"n": n, "raw_median": st.median(rv), "raw_best": max(rv),
                                "raw_q25": st.quantiles(rv, n=4)[0], "harness_median": st.median(hv),
                                "harness_best": max(hv), "definition": next(g["definition"] for g in dq["categories"]
                                                                           if g["category"] == c)}
        P(f"{c:24} {n:>3} {st.median(rv):>10.1f} {max(rv):>8.1f} {st.median(hv):>14.1f} {max(hv):>12.1f}")
    del hs

    # ---- 2. paired: same model alone vs inside a harness
    P("\n## Same model, alone vs in a harness (points gained per category)")
    pairs = []
    for h in hs_ok:
        r = raw.get(norm(h["model"]))
        if not r:
            continue
        g = {c: catpct(h, c) - catpct(r, c) for c in cats}
        pairs.append({"harness": h["harness"], "model": h["model"], "raw": r["accuracy"], "in_harness": h["accuracy"],
                      "gain": round(h["accuracy"] - r["accuracy"], 1), "by_category": g})
    out["pairs"] = pairs
    P(f"{len(pairs)} pairs (harness runs the page reports as broken are left out: {sorted(BROKEN)})")
    P(f"{'category':24} {'median gain':>11} {'mean gain':>9} {'pairs gaining':>13} {'pairs losing':>12}")
    gains = {}
    for c in cats:
        v = [p["by_category"][c] for p in pairs]
        gains[c] = {"median": st.median(v), "mean": st.mean(v), "up": sum(x > 0 for x in v),
                    "down": sum(x < 0 for x in v)}
        P(f"{c:24} {st.median(v):>11.1f} {st.mean(v):>9.1f} {gains[c]['up']:>13} {gains[c]['down']:>12}")
    out["gain_by_category"] = gains
    P("\nper pair: " + "; ".join(f"{p['harness']}/{p['model']} {p['raw']}->{p['in_harness']}" for p in pairs))

    # ---- 3. declining vs accuracy (raw)
    acc = [r["accuracy"] for r in dq["raw"]]
    dec = [r["declined"] for r in dq["raw"]]
    out["declined_corr"] = st.correlation(acc, dec)
    P(f"\nraw models: correlation of accuracy with declined rate = {out['declined_corr']:.2f} "
      f"(declined median {st.median(dec):.1f}%, range {min(dec)}-{max(dec)}%)")

    # ---- 4. takeoff: count lines vs measured lines
    P("\n## Quantity takeoff: share of lines inside tolerance, count lines vs measured lines")
    P(f"{'run':58} {'all':>6} {'counts':>12} {'measured':>12}")
    tk = []
    for r in d["takeoff_rows"]:
        c = dict((k, v) for k, v in r["cells"] if k not in ("num-col basis-col", "num-col"))
        basis = [v for k, v in r["cells"] if k == "num-col basis-col"]
        is_h = any(k == "num-col" and "pts" in v or "raw run" in v for k, v in r["cells"])
        cnt = re.match(r"(\d+)% of (\d+)", basis[0]) if basis else None
        mea = re.match(r"(\d+)% of (\d+)", basis[1]) if len(basis) > 1 else None
        row = {"run": c.get("model-cell", ""), "model": c.get("lab", ""), "harness": is_h,
               "all": float(c["num-col acc"].rstrip("%")),
               "counts_pct": int(cnt.group(1)) if cnt else None, "counts_n": int(cnt.group(2)) if cnt else None,
               "measured_pct": int(mea.group(1)) if mea else None, "measured_n": int(mea.group(2)) if mea else None}
        tk.append(row)
    for grp, name in ((True, "in a harness"), (False, "model alone (API)")):
        rs = [r for r in tk if r["harness"] == grp]
        both = [r for r in rs if r["counts_pct"] is not None and r["measured_pct"] is not None
                and (r["measured_n"] or 0) >= 20 and (r["counts_n"] or 0) >= 20]
        if not both:
            P(f"{name}: no runs with >= 20 answered lines of each kind")
            continue
        cm = st.median(r["counts_pct"] for r in both)
        mm = st.median(r["measured_pct"] for r in both)
        out["takeoff"][name] = {"runs": len(rs), "runs_with_both": len(both), "counts_median": cm,
                                "measured_median": mm, "counts_best": max(r["counts_pct"] for r in both),
                                "measured_best": max(r["measured_pct"] for r in both),
                                "best_all": max(r["all"] for r in rs)}
        P(f"{name}: {len(rs)} runs, {len(both)} with >= 20 answered lines of each kind; median count-line accuracy "
          f"{cm}%, measured-line {mm}%; best count {out['takeoff'][name]['counts_best']}%, best measured "
          f"{out['takeoff'][name]['measured_best']}%; best overall {out['takeoff'][name]['best_all']}%")
    for r in tk[:6]:
        P(f"  {r['run'][:56]:58} {r['all']:>5}% {str(r['counts_pct'])+'% of '+str(r['counts_n']):>12} "
          f"{str(r['measured_pct'])+'% of '+str(r['measured_n']):>12}")
    out["takeoff_rows"] = tk

    # ---- 5. construction management: per job
    P("\n## Construction management: score per job (8 runs, all inside a harness)")
    jobs = ["Estimate", "Programme", "Progress update", "Procurement", "Contract admin", "Cost report"]
    per = {j: [] for j in jobs}
    for r in d["cm_rows"]:
        for j in jobs:
            m = re.search(re.escape(j) + r" ([\d.]+)", r["detail"])
            if m:
                per[j].append(float(m.group(1)))
    for j in jobs:
        out["cm"][j] = {"n_runs": len(per[j]), "median": st.median(per[j]), "best": max(per[j])}
        P(f"  {j:16} median {st.median(per[j]):5.1f}  best {max(per[j]):5.1f}  ({len(per[j])} runs)")
    (D / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (D / "tables.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if pairs and all(len(v) == 8 for v in per.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
