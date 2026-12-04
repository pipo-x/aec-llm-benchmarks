"""Turn each downloaded AEC benchmark into ONE JSONL file of questions with a common layout:

  {"benchmark", "id", "task", "question", "instruction", "options", "answer", "inputs", "language", "meta"}

  question     the text the model is asked, as the benchmark wrote it (never translated or edited)
  instruction  the benchmark's own prompt around the question, when it has one (else null)
  options      multiple-choice options when the benchmark stores them separately (else null; AECBench
               keeps its A-D options inside the question text)
  answer       the benchmark's reference answer as stored (text, letter, JSON object or code)
  inputs       files the question needs (drawing image, PDF set, IFC model), as source URLs
  meta         everything else the source row carries

Reads raw/ only (data: nothing downloaded is imported or executed; the BEM prompts and AECV's rules
are .py files read with `ast`). Writes questions/<benchmark>.jsonl and prints counts per task. A
benchmark with zero questions is a failure (exit 2).

  python convert.py
"""

from __future__ import annotations

import ast
import csv
import json
import sys
import tomllib
from collections import Counter
from pathlib import Path
from urllib.parse import quote

BASE = Path(__file__).resolve().parents[1]  # the repo root
RAW, OUT = BASE / "raw", BASE / "questions"

AECBENCH_TASKS = {  # file prefix -> (cognitive level, task) in English, from the paper's task list
    "1-1": ("1 memorization", "building code memorization"),
    "1-2": ("1 memorization", "professional terminology"),
    "1-3": ("1 memorization", "abbreviation recognition"),
    "2-1": ("2 understanding", "code clause interpretation"),
    "2-2": ("2 understanding", "general design knowledge QA"),
    "2-3": ("2 understanding", "code clause interpretation (tables)"),
    "3-1": ("3 reasoning", "design decision making"),
    "3-2": ("3 reasoning", "building type classification"),
    "3-3": ("3 reasoning", "design decision making (tables)"),
    "4-1": ("4 calculation", "calculation in architectural design"),
    "4-2": ("4 calculation", "calculation in MEP design"),
    "4-3": ("4 calculation", "calculation in construction"),
    "4-4": ("4 calculation", "calculation in engineering economics"),
    "5-1-1": ("5 application", "discipline identification"),
    "5-1-2": ("5 application", "text error correction"),
    "5-1-3": ("5 application", "compliance review"),
    "5-1-4": ("5 application", "brand compliance verification"),
    "5-1-5": ("5 application", "information extraction"),
    "5-2-1": ("5 application", "architectural design evaluation"),
    "5-2-2": ("5 application", "structural design evaluation"),
    "5-3-1": ("5 application", "design scheme recommendation"),
    "5-3-2": ("5 application", "report generation"),
    "5-3-3": ("5 application", "tender information verification"),
}
IFC_CATEGORIES = {"1": "direct information retrieval", "2": "computational aggregation",
                  "3": "geometric/spatial computation", "4": "incomplete information"}
BEM_HVAC = {"1": "DX AC + electric heater", "2": "DX AC + fuel burner", "3": "DX air-source heat pump",
            "4": "VRF", "5": "DOAS + VRF, multiple AHUs", "6": "DOAS + FCU, multiple AHUs", "7": "FCU",
            "8": "VAV, multiple AHUs", "9": "hybrid VAV + FCU"}
BEM_GEOM = {"1": "U-shaped, gable roof", "2": "U-shaped, flat roof", "3": "T-shaped, gable roof",
            "4": "T-shaped, flat roof", "5": "rectangular, hip roof", "6": "rectangular, gable roof",
            "7": "rectangular, flat roof", "8": "rectangular core-perimeter, hip roof",
            "9": "rectangular core-perimeter, gable roof", "10": "rectangular core-perimeter, flat roof"}


def row(bench: str, id_: str, task: str, question: str, *, instruction: str | None = None,
        options: list | None = None, answer=None, inputs: list | None = None, language: str = "en",
        meta: dict | None = None) -> dict:
    return {"benchmark": bench, "id": id_, "task": task, "question": question, "instruction": instruction,
            "options": options, "answer": answer, "inputs": inputs or [], "language": language,
            "meta": meta or {}}


def gh_url(repo: str, branch: str, path: str) -> str:
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{quote(path)}"


def aecbench() -> list[dict]:
    out = []
    files = sorted((RAW / "AECBench/data/one-shot").glob("*.json"))
    for p in files:
        prefix = next(k for k in sorted(AECBENCH_TASKS, key=len, reverse=True) if p.stem.startswith(k))
        level, task = AECBENCH_TASKS[prefix]
        for i, q in enumerate(json.loads(p.read_text(encoding="utf-8-sig")), 1):
            # 5-2-1 and 5-2-2 name the field "new_prompts"
            text = q["question"] if "question" in q else q["new_prompts"]
            out.append(row("AECBench", f"{prefix}-{i:04d}", task, text.strip(),
                           instruction=q["instruction"].strip(), answer=q["answer"], language="zh",
                           meta={"task_id": prefix, "level": level, "source_file": p.name}))
    return out


def aecv() -> list[dict]:
    out, repo = [], "AECFoundry/AECV-Bench"
    tree = (RAW / "AECV-Bench/tree.txt").read_text().splitlines()
    # use case 1: the counting prompt (registered intro + the repo's COUNTING_RULES, read with ast)
    rules_src = (RAW / "AECV-Bench/src/analyzers/prompts.py").read_text(encoding="utf-8-sig")
    rules = next(n.value.value for n in ast.parse(rules_src).body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "COUNTING_RULES")
    intro = ("You are an expert floor-plan analyst trained to interpret architectural and engineering "
             "drawings in any language.\n\nYour task is to fully understand the drawing first, then count the "
             "elements exactly according to the rules below, and then return ONLY the JSON strictly following "
             "the provided schema.")
    for m in sorted((RAW / "AECV-Bench").rglob("Use Case 1 - Object Counting/*/*/metadata.json")):
        img_id = m.parent.name
        imgs = [t for t in tree if f"/{img_id}/" in t and t.startswith("data/Use Case 1")
                and t.lower().endswith((".png", ".jpg", ".jpeg"))]
        out.append(row("AECV-Bench", f"count/{img_id}", "object counting (floor plan)",
                       "Count the doors, windows, spaces, bedrooms and toilets on this floor plan.",
                       instruction=intro + "\n\n" + rules.strip(),
                       answer=json.loads(m.read_text(encoding="utf-8-sig")),
                       inputs=[gh_url(repo, "main", t) for t in imgs], meta={"use_case": 1}))
    # use case 2: drawing-grounded questions
    for p in sorted((RAW / "AECV-Bench").rglob("labels/*.json")):
        j = json.loads(p.read_text(encoding="utf-8-sig"))
        img = next((t for t in tree if t.startswith("data/Use Case 2") and "/images/" in t
                    and Path(t).stem == j["image_id"]), None)
        for kind in ("ocr_qa", "spatial_qa", "comparison_qa", "counting_qa"):
            for q in j.get(kind) or []:
                extra = {k: v for k, v in q.items() if k not in ("id", "task", "question", "answer")}
                out.append(row("AECV-Bench", f"qa/{j['image_id']}/{q['id']}", f"{kind.removesuffix('_qa')}: {q['task']}",
                               q["question"], answer=q["answer"],
                               inputs=[gh_url(repo, "main", img)] if img else [],
                               meta={"use_case": 2, **extra}))
    return out


def nomic() -> list[dict]:
    out = []
    root = next((RAW / "aec-bench").iterdir())
    for t in sorted(root.glob("tasks/*/*/*/task.toml")):
        d = t.parent
        scope, family, name = d.parts[-3], d.parts[-2], d.name
        toml = tomllib.loads(t.read_text(encoding="utf-8-sig"))
        man = d / "environment/manifest.jsonl"
        inputs = [json.loads(x)["key"] for x in man.read_text().splitlines() if x.strip()] if man.exists() else []
        gt = json.loads((d / "gt.json").read_text(encoding="utf-8-sig"))
        out.append(row("AEC-Bench", f"{scope}/{family}/{name}", f"{scope}/{family}",
                       (d / "instruction.md").read_text(encoding="utf-8-sig").strip(), answer=gt, inputs=inputs,
                       meta={"difficulty": toml.get("metadata", {}).get("difficulty"),
                             "tags": toml.get("metadata", {}).get("tags")}))
    return out


def cequest() -> list[dict]:
    j = json.loads((RAW / "CEQuest/CEQuest_v0.1.json").read_text(encoding="utf-8-sig"))
    return [row("CEQuest", str(q["Problem ID"]), q["Question Type"], q["Question"].strip(),
                options=q.get("Options") or None, answer=q["Correct Answer"]) for q in j["questions"]]


def drafter() -> list[dict]:
    out = []
    for p in sorted((RAW / "DrafterBench/drafter_tasks").glob("*.json")):
        for q in json.loads(p.read_text(encoding="utf-8-sig")):
            meta = {k: v for k, v in q.items() if k not in ("Tasktype", "Id", "Instruction", "Groundtruth")}
            meta["system_prompt_file"] = f"raw/DrafterBench/prompts/{q['Tasktype']}.txt"
            out.append(row("DrafterBench", f"{q['Tasktype']}-{q['Id']:03d}", q["Tasktype"],
                           q["Instruction"].strip(), answer=q["Groundtruth"].strip(), meta=meta))
    return out


def ifc() -> list[dict]:
    split = {r["id"]: r["split"] for r in csv.DictReader((RAW / "IFC-Bench/questions/eval-split-hellin2026.csv").open(encoding="utf-8-sig"))}
    out = []
    for r in csv.DictReader((RAW / "IFC-Bench/questions/ifc-bench-v2.csv").open(encoding="utf-8-sig")):
        ifc_path = f"projects/{r['project']}/{r['ifc_model']}.ifc"
        out.append(row("IFC-Bench", r["id"], IFC_CATEGORIES.get(r["category"], r["category"]), r["question"].strip(),
                       answer=r["ground_truth"].strip(),
                       inputs=[f"https://huggingface.co/datasets/sylvainHellin/ifc-bench/resolve/main/{ifc_path}"],
                       meta={"project": r["project"], "ifc_model": r["ifc_model"], "category": r["category"],
                             "split_hellin2026": split.get(r["id"])}))
    return out


def bem() -> list[dict]:
    out = []
    for sub, kind in (("detailed_prompt_test/detailed_prompts.py", "detailed (scalability)"),
                      ("general_prompt_test/general_prompts.py", "general (robustness)")):
        tree = ast.parse((RAW / "LLM-BEM-Engineer" / sub).read_text(encoding="utf-8-sig"))
        for n in tree.body:
            if not (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)):
                continue
            v = n.value
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                text = v.value
            elif isinstance(v, ast.JoinedStr) and all(isinstance(x, ast.Constant) for x in v.values):
                text = "".join(x.value for x in v.values)
            else:
                print(f"  BEM: {n.targets[0].id} is not a plain string, skipped")
                continue
            name = n.targets[0].id
            parts = name.split("_")
            meta = {}
            if kind.startswith("detailed") and len(parts) >= 4 and parts[-2].isdigit() and parts[-1].isdigit():
                meta = {"hvac_system": BEM_HVAC.get(parts[-2]), "geometry": BEM_GEOM.get(parts[-1])}
            out.append(row("LLM-BEM-Engineer", name, kind, text.strip(), answer=None,
                           meta={**meta, "note": "no reference answer: the repo's .idf files are LLM-generated models"}))
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, fn in (("AECBench", aecbench), ("AECV-Bench", aecv), ("AEC-Bench", nomic), ("CEQuest", cequest),
                     ("DrafterBench", drafter), ("IFC-Bench", ifc), ("LLM-BEM-Engineer", bem)):
        rows = fn()
        ids = Counter(r["id"] for r in rows)
        dup = [k for k, c in ids.items() if c > 1]
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{name}: {len(rows)} questions, {len(Counter(r['task'] for r in rows))} tasks"
              + (f", DUPLICATE IDS {dup[:5]}" if dup else ""))
        for t, c in sorted(Counter(r["task"] for r in rows).items()):
            print(f"    {c:5d}  {t}")
        if not rows or dup:
            bad = 1
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
