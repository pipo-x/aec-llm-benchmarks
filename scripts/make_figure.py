"""Draw the README figures from the repo's own aggregate files (no benchmark data needed).

  python scripts/make_figure.py        writes examples/evidence_not_operation.png,
                                       examples/what_the_questions_ask.png (from analysis/stats.json) and
                                       examples/detector_vs_models.png (from harness/proofs/aecv_detector_result.json)

The first figure:

Left: AECV-Bench floor plans with 1 to 4 doors (24 plans, 28 models). Share of exact counts per class, for the
classes that have 1 to 4 items on those plans: the count is the same size, only what is counted differs.
Right: AECV-Bench's 192 sheet questions (29 models, the benchmark's own judge), mean score by where the answer
sits, on the blind tagging.
Numbers: hypotheses/pilot/counting.json (T2b) and hypotheses/pilot/qa_blind_tags.json (by_evidence).

EXCLUDED DIMENSION: everything the two tables exclude. The two panels use different graders, so compare bars
inside a panel, not across panels.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BASE = Path(__file__).resolve().parents[1]  # the repo root
OUT = BASE / "examples/evidence_not_operation.png"
BAR, INK, SOFT, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"


def panel(ax, title: str, rows: list[tuple[str, float]]) -> None:
    rows = sorted(rows, key=lambda r: r[1])
    names, vals = [r[0] for r in rows], [r[1] for r in rows]
    ax.barh(names, vals, color=BAR, height=0.55)
    for y, v in enumerate(vals):
        ax.text(v + 0.015, y, f"{v:.2f}", va="center", ha="left", fontsize=10, color=INK)
    ax.set_xlim(0, 1.08)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(axis="x", colors=SOFT, labelsize=9, length=0)
    ax.tick_params(axis="y", colors=INK, labelsize=10, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, loc="left", fontsize=10.5, color=INK, pad=10)


GREY = "#a6a6a6"   # every other category or model, so the highlighted bar is the only coloured one


def style(ax) -> None:
    ax.tick_params(axis="x", colors=SOFT, labelsize=9, length=0)
    ax.tick_params(axis="y", colors=INK, labelsize=9.5, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)


def what_questions_ask() -> int:
    """examples/what_the_questions_ask.png: the 16,965 questions by what they ask, from analysis/stats.json
    (capability_total, capability_by_benchmark). One label per question, from the task-label mapping in
    scripts/analyse.py.

    EXCLUDED DIMENSION: the stricter pass that keeps 145 + 9 drawn-element questions (it lives in
    scripts/count_find.py, not in stats.json), and whether a question shows a drawing at all.
    """
    s = json.loads((BASE / "analysis/stats.json").read_text())
    tot, by = s["capability_total"], s["capability_by_benchmark"]
    if not tot or sum(tot.values()) != s["total_questions"]:
        print(f"capability counts {sum(tot.values())} do not add up to total_questions {s['total_questions']}")
        return 2
    target = "find / count elements"
    rows = sorted(tot.items(), key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=200)
    cols = [BAR if k == target else GREY for k, _ in rows]
    ax.barh([k for k, _ in rows], [v for _, v in rows], color=cols, height=0.62)
    for y, (k, v) in enumerate(rows):
        ax.text(v + 60, y, f"{v:,}", va="center", ha="left", fontsize=9, color=INK)
    split = ", ".join(f"{b} {c[target]}" for b, c in sorted(by.items(), key=lambda r: -r[1].get(target, 0))
                      if c.get(target))
    y = [k for k, _ in rows].index(target)
    ax.annotate(f"{split}\n(MechVQA and DesignQA are not building benchmarks)", (tot[target], y),
                xytext=(60, -2), textcoords="offset points", va="top", fontsize=8.5, color=SOFT)
    ax.set_xlim(0, max(tot.values()) * 1.12)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Questions", fontsize=9, color=SOFT)
    style(ax)
    share = tot[target] / s["total_questions"]
    ax.set_title(f"Only {tot[target]:,} of {s['total_questions']:,} questions ({share:.1%}) ask a model to find or "
                 f"count drawn things\nWhat the questions in 11 public AEC benchmarks ask, one label per question",
                 loc="left", fontsize=10.5, color=INK, pad=10)
    fig.tight_layout()
    out = BASE / "examples/what_the_questions_ask.png"
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"wrote {out.relative_to(BASE)}: {len(rows)} bars, {sum(tot.values()):,} questions")
    return 0


def detector_vs_models() -> int:
    """examples/detector_vs_models.png: doors + windows counted on 65 AECV-Bench plans, the frozen detector against
    the 28 models' published answers, from harness/proofs/aecv_detector_result.json.

    EXCLUDED DIMENSION: doors and windows apart (the detector has one class), AECV's counting rules (not applied
    to the detector), and a fair pick of the best model (chosen after the fact on the same plans).
    """
    d = json.loads((BASE / "harness/proofs/aecv_detector_result.json").read_text())
    rows = [(name, v["exact"], v["within_1"]) for name, v in d["vlm"].items()]
    if len(rows) < 2:
        print("fewer than two models in the result file")
        return 2
    rows.append(("the detector", d["detector"]["exact"], d["detector"]["within_1"]))
    rows.sort(key=lambda r: (r[1], r[2]))
    names = [r[0] for r in rows]
    cols = [BAR if n == "the detector" else GREY for n in names]
    fig, axes = plt.subplots(1, 2, figsize=(8, 7.6), dpi=200, sharey=True)
    for ax, i, label, med in ((axes[0], 1, "Exact count", d["median_vlm"]["exact"]),
                              (axes[1], 2, "Within ±1", d["median_vlm"]["within_1"])):
        vals = [r[i] * 100 for r in rows]
        ax.barh(names, vals, color=cols, height=0.66)
        for y, (n, v) in enumerate(zip(names, vals)):
            if n == "the detector" or n == d["best_vlm"]:
                ax.text(max(v, med * 100) + 1.2, y, f"{v:.1f}%", va="center", ha="left", fontsize=8.5, color=INK)
        ax.axvline(med * 100, color=SOFT, linewidth=1)
        ax.text(med * 100 + 1, len(rows) - 0.3, f"median of {len(d['vlm'])} models {med * 100:.1f}%", fontsize=8,
                color=SOFT, va="bottom")
        ax.set_xlim(0, 80)
        ax.set_xlabel(f"{label}, share of {d['detector']['plans']} plans (%)", fontsize=9, color=SOFT)
        style(ax)
    axes[0].tick_params(axis="y", labelsize=8)
    for t in axes[0].get_yticklabels():
        if t.get_text() == "the detector":
            t.set_fontweight("bold")
    fig.suptitle(f"A frozen door and window detector counted no better than the median model\n"
                 f"Doors + windows on {d['detector']['plans']} AECV-Bench floor plans; models as the benchmark "
                 f"published them", x=0.01, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    out = BASE / "examples/detector_vs_models.png"
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"wrote {out.relative_to(BASE)}: {len(rows)} bars per panel")
    return 0


def main() -> int:
    c = json.loads((BASE / "hypotheses/pilot/counting.json").read_text())
    q = json.loads((BASE / "hypotheses/pilot/qa_blind_tags.json").read_text())
    t2b = c["T2b_same_plans_few_doors"]
    kind = {"Door": "doors (drawn symbol)", "Window": "windows (drawn symbol)", "Space": "spaces (enclosed geometry)",
            "Bedroom": "bedrooms (text label)", "Toilet": "toilets (text label)"}
    left = [(kind[k], v["acc"]) for k, v in t2b["by_class"].items()]
    name = {"text": "printed text", "geometry": "drawn geometry", "symbol": "drawn symbols", "table": "a table or schedule"}
    right = [(f"{name[k]} ({q['by_evidence'][k]['questions']} q)", q["by_evidence"][k]["acc"]) for k in name]
    if not left or not right:
        print("no rows")
        return 2
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), dpi=150)
    panel(axes[0], f"Share of exact counts, 1 to 4 items\n(the same {t2b['plans']} floor plans, {c['n_models']} models)", left)
    panel(axes[1], f"Mean score, by where the answer sits\n({q['questions']} sheet questions, "
                   f"{q['models_per_question'][0]} models)", right)
    fig.tight_layout(w_pad=3)
    OUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUT, facecolor="white")
    print(f"wrote {OUT.relative_to(BASE)}: {len(left)} + {len(right)} bars")
    plt.close(fig)
    return what_questions_ask() or detector_vs_models()


if __name__ == "__main__":
    sys.exit(main())
