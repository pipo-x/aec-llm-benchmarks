"""Parse the three ContractorOS benchmark pages (saved 2026-11-07 in raw/ContractorOS/2026-11-07/) into JSON.

  python question_map/scripts/parse_contractoros.py

Reads only the saved HTML (no network). Writes question_map/contractoros/contractoros.json and prints checks.
ContractorOS has NOT published its questions; this is the published scores only (per model, per category).

EXCLUDED DIMENSION: anything not on the page. Category scores are percentages of a small n (3 to 34 questions);
a row is one run (the page says repeat runs move 1.1 to 5.4 points)."""

import html
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # the repo root
RAW = BASE / "raw/ContractorOS/2026-11-07"
OUT = BASE / "question_map/contractoros"


def text(s: str) -> str:
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def cells(row: str) -> list[tuple[str, str]]:
    return [(c, text(v)) for c, v in re.findall(r'<td class="([^"]*)"[^>]*>(.*?)</td>', row, flags=re.S)]


def pct(s: str) -> float | None:
    m = re.search(r"(-?[\d.]+)%", s)
    return float(m.group(1)) if m else None


def rows_of(page: str) -> list[dict]:
    """Each leaderboard row followed by its detail panel."""
    out = []
    parts = re.split(r'(?=<tr class="lb-row")', page)
    for p in parts[1:]:
        head, _, rest = p.partition('<tr class="detail-row"')
        detail = rest.split("</tr>")[0] if rest else ""
        # the detail panel ends at the next lb-row; take up to the closing of the detail's table cell
        title = text(m.group(1)) if (m := re.search(r"<h3[^>]*>(.*?)</h3>", detail, flags=re.S)) else ""
        note = text(m.group(1)) if (m := re.search(r'<div class="detail-head".*?<p[^>]*>(.*?)</p>', detail, flags=re.S)) else ""
        cats = []
        for name, score, n in re.findall(r'<span class="cat-name"[^>]*>(.*?)</span>\s*<span class="cat-score"[^>]*>\s*'
                                         r'([^<]*?)\s*<span class="cat-n"[^>]*>(.*?)</span>', detail, flags=re.S):
            cats.append({"category": text(name), "pct": pct(score), "n": int(re.search(r"\d+", n).group())})
        out.append({"cells": cells(head), "title": title, "note": note, "categories": cats, "detail_text": text(detail)})
    return out


def drawing_qa(page: str) -> dict:
    gloss = []
    for name, n, blurb in re.findall(r'<h3[^>]*>([^<]*)</h3>\s*<span class="gloss-n"[^>]*>(\d+) questions</span>.*?'
                                     r'<p[^>]*>(.*?)</p>', page, flags=re.S):
        gloss.append({"category": text(name), "n_all_169": int(n), "definition": text(blurb)})
    raw, harness = [], []
    for r in rows_of(page):
        cl = [k for k, _ in r["cells"]]
        get = lambda key: next((v for k, v in r["cells"] if k == key), "")  # noqa: E731
        base = {"rank": get("rank"), "accuracy": pct(get("num-col acc")), "categories": r["categories"],
                "title": r["title"], "note": r["note"]}
        if "num-col cost" in cl:  # raw model table: model (+ id), lab, accuracy, cost; declined is in the note
            mid = get("model-cell")
            idm = re.search(r"\S+/\S+$", mid)
            dm = re.search(r"declined ([\d.]+)%", r["note"])
            raw.append({**base, "model": mid[: idm.start()].strip() if idm else mid,
                        "model_id": idm.group() if idm else "", "lab": get("lab"),
                        "declined": float(dm.group(1)) if dm else 0.0, "cost_usd": get("num-col cost")})
        else:  # harness table: harness, model, accuracy, delta vs raw
            d = get("num-col delta")
            harness.append({**base, "harness": get("model-cell"), "model": get("lab"),
                            "delta_vs_raw": float(d.replace("−", "-").replace("+", "")) if re.search(r"\d", d) else None})
    return {"categories": gloss, "raw": raw, "harness": harness}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    main_page = (RAW / "main.html").read_text(encoding="utf-8")
    dq = drawing_qa(main_page)
    take = rows_of((RAW / "takeoff.html").read_text(encoding="utf-8"))
    cm = rows_of((RAW / "construction-management.html").read_text(encoding="utf-8"))
    out = {"source": "https://contractoros.build/benchmarks/ (+ /takeoff/, /construction-management/), saved 2026-11-07",
           "drawing_qa": dq,
           "takeoff_rows": [{"cells": r["cells"], "title": r["title"], "detail": r["detail_text"]} for r in take],
           "cm_rows": [{"cells": r["cells"], "title": r["title"], "detail": r["detail_text"]} for r in cm]}
    (OUT / "contractoros.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    # checks: counts must match what the page states
    print(f"glossary categories {len(dq['categories'])}, sum n {sum(g['n_all_169'] for g in dq['categories'])} (page: 169)")
    print(f"raw models {len(dq['raw'])} (page: 38), harness rows {len(dq['harness'])} (page: 23)")
    print(f"takeoff rows {len(take)}, cm rows {len(cm)}")
    bad = [r["model"] for r in dq["raw"] + dq["harness"] if len(r["categories"]) != 9]
    print(f"rows without 9 categories: {bad}")
    for r in dq["raw"][:2] + dq["harness"][:2]:
        print(" ", r.get("harness", "API"), r["model"], r["accuracy"], r.get("declined"), r.get("delta_vs_raw"),
              [(c["category"][:8], c["pct"], c["n"]) for c in r["categories"]])
    ok = len(dq["categories"]) == 9 and len(dq["raw"]) == 38 and len(dq["harness"]) == 23 and not bad
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
