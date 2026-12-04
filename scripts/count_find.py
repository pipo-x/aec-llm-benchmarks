"""Pull out, from every benchmark we hold, the questions that hand a model a DRAWING (image or PDF) and ask it
to COUNT or FIND the things drawn on it (doors, valves, symbols), one file per benchmark in count_find/.

  python count_find.py

Sources: questions/AECV-Bench.jsonl and questions/DrawingVQA.jsonl (already converted), plus three new ones
read from raw/: BlueprintSymVL (Zenodo zip, unpacked), PIDQA (two counting CSVs), Circuit-VQA (test-split
counting questions fetched by fetch_circuitvqa_counts.py).

Each row keeps the common layout (benchmark, id, task, question, instruction, options, answer, inputs,
language, meta) and adds:
  ask        "count" | "count with a condition" | "find"
  asset      what is counted or found, as the benchmark names it
  exemplar   the picture of the symbol the model is shown, if any (a legend or example crop), else null
  inputs_public  whether the drawing itself can be downloaded
Prints a count per benchmark and ask; a benchmark yielding zero rows is a failure (exit 2).

Left out on purpose (said in the README): questions answered by reading text (a schedule, a legend's
totals, a sheet list), AEC-Bench (it finds callouts and references, not drawn assets), MechVQA and DesignQA
(machine parts and a race car), Circuit-VQA's "which symbol is leftmost" questions.

EXCLUDED DIMENSION: whether each answer key is right; the AECV split between "drawn" and "read" counts is
a keyword rule, checked by eye on the 45 AECV counting questions only."""

import collections
import csv
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
OUT = BASE / "count_find"
# counts that come from reading a table or a legend's totals, not from finding drawn things
READ_NOT_FIND = re.compile(r"schedule|consult|abbreviation|sheet list|\bsheets\b|according to the legend|"
                           r"indicated in the legend|issuance|elevations are shown|sections are shown|"
                           r"details are available|column schedules", re.I)
# counts of parts of the SHEET or of annotation, not of drawn building elements (added 2026-10-30 after
# a check found DrawingVQA rows counting views, notes and tables, and AECV rows counting levels and lines)
NOT_ASSET = re.compile(r"\btables?\b|detail views?|\bdetails\b|sub-drawings?|\bnotes?\b|\btags?\b|callouts?|"
                       r"\blevels?\b|\bpaths?\b|division lines|column types|more detail about", re.I)
COUNTQ = re.compile(r"\bhow many\b|\bcount\b|\bnumber of\b|\btally\b|\bquantity\b|\benumerate\b", re.I)
WHERE = re.compile(r"\bwhere\b|\blocat(e|ed|ion)\b", re.I)


def load(name: str) -> list[dict]:
    p = BASE / "questions" / f"{name}.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def row(base: dict, ask: str, asset: str, exemplar, public: bool) -> dict:
    return {**base, "ask": ask, "asset": asset, "exemplar": exemplar, "inputs_public": public}


def aecv() -> list[dict]:
    out = []
    for r in load("AECV-Bench"):
        t, q = r["task"], r["question"]
        if t.startswith("object counting"):
            out.append(row(r, "count", "door, window, space, bedroom, toilet", None, True))
        elif t.startswith("counting:") and not READ_NOT_FIND.search(q) and not NOT_ASSET.search(q):
            out.append(row(r, "count", t.split(":", 1)[1].strip(), None, True))
        elif t == "spatial: item_location":
            out.append(row(r, "find", t.split(":", 1)[1].strip(), None, True))
    return out


def drawingvqa() -> list[dict]:
    out = []
    for r in load("DrawingVQA"):
        q = r["question"]
        if READ_NOT_FIND.search(q) or NOT_ASSET.search(q):
            continue
        if COUNTQ.search(q):
            out.append(row(r, "count", "", None, False))
        elif WHERE.search(q):
            out.append(row(r, "find", "", None, False))
    return out


def blueprintsymvl() -> list[dict]:
    root = BASE / "raw/BlueprintSymVL/unz/BlueprintSymVL"
    out = []
    for qf in sorted(root.glob("*/*/*/*_q.txt")):
        version, scenario, cls = qf.parts[-4], qf.parts[-3], qf.parts[-2]
        stem = qf.name.removesuffix("_q.txt")
        lines = (qf.parent / f"{stem}_a.txt").read_text(encoding="utf-8-sig").splitlines()
        labels = [x.strip() for x in lines[1:] if x.strip() and x.strip() != "Labels:"]
        short = cls.split("_")[0]
        rel = qf.parent.relative_to(BASE / "raw/BlueprintSymVL/unz")
        out.append({
            "benchmark": "BlueprintSymVL", "id": f"{version}/{scenario}/{cls}/{stem}",
            "task": f"{version} / {scenario}", "question": qf.read_text(encoding="utf-8-sig").strip(),
            "instruction": None, "options": None, "answer": int(lines[0].strip()),
            "inputs": [f"zenodo:17250377/{rel}/{stem}.jpg"], "language": "en",
            "meta": {"instance_tags": labels, "region_px": "860x860", "source": "Digitize-PID (synthetic P&ID)",
                     "symbols_in_region_file": f"{rel}/{stem}.txt"},
            "ask": "count", "asset": cls.replace("_", " "),
            "exemplar": {"standard": f"Example Symbols/{short}.jpg", "alternate": f"Alternative Example Symbols/{short}.jpg",
                         "crop": f"Symbol crops/{short}.png"},
            "inputs_public": True,
        })
    return out


def pidqa() -> list[dict]:
    out = []
    sheet = "github.com/mgupta70/PID-KnowledgeGraph-demo/blob/main/media/one_shot_symbols.png"
    for fname, ask in (("simple_counting.csv", "count"), ("spatial_counting.csv", "count with a condition")):
        # the row number is part of the id: spatial counting asks some (sheet, class pair) twice in
        # different words, so sheet + classes alone repeat (1,065 times; found 2026-10-30)
        for i, r in enumerate(csv.DictReader((BASE / "raw/PIDQA" / fname).open(encoding="utf-8-sig"))):
            n = r["P&ID_number"]
            if ask == "count":
                asset, key = f"symbol class {r['Symbol_Class']}", f"{n}/c{r['Symbol_Class']}/{i}"
            else:
                asset, key = f"symbol class {r['Symbol_XX']} next to class {r['Symbol_YY']}", f"{n}/s{r['Symbol_XX']}-{r['Symbol_YY']}/{i}"
            out.append({
                "benchmark": "PIDQA", "id": key, "task": r["Type"], "question": r["Question"].strip(),
                "instruction": None, "options": None, "answer": int(r["GT"]),
                "inputs": [f"Dataset-P&ID sheet {n} (Google Drive, Paliwal et al. 2021)"], "language": "en",
                "meta": {"cypher": r["Cypher"], "template_id": r["Q_id"]},
                "ask": ask, "asset": asset, "exemplar": {"symbol_sheet": sheet}, "inputs_public": True,
            })
    return out


def circuitvqa() -> list[dict]:
    out = []
    p = BASE / "raw/CircuitVQA/test_counting.jsonl"
    for i, x in enumerate(json.loads(s) for s in p.read_text(encoding="utf-8").splitlines()):
        ask = "count" if x["qtype"] == "count" else "count with a condition"
        out.append({
            "benchmark": "Circuit-VQA", "id": f"test/{i:05d}", "task": x["qtype"], "question": x["question"],
            "instruction": None, "options": None, "answer": x["answer"],
            "inputs": [f"hf:IKENNA113/circuitvqa/{x['image']}"], "language": "en", "meta": {},
            "ask": ask, "asset": x["symbol"] or "", "exemplar": None, "inputs_public": True,
        })
    return out


def main() -> int:
    OUT.mkdir(exist_ok=True)
    sets = {"AECV-Bench": aecv(), "DrawingVQA": drawingvqa(), "BlueprintSymVL": blueprintsymvl(),
            "PIDQA": pidqa(), "Circuit-VQA": circuitvqa()}
    bad = 0
    for name, rows in sets.items():
        asks = collections.Counter(r["ask"] for r in rows)
        print(f"{name:15} {len(rows):6}  {dict(asks)}")
        if not rows:
            bad = 1
            continue
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
