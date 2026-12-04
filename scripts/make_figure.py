"""Draw the README figure from two published result files (no benchmark data needed).

  python scripts/make_figure.py        writes examples/evidence_not_operation.png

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
