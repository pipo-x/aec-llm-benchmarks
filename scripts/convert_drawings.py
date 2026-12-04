"""Second batch (2026-10-27): the drawing-image benchmarks, one JSONL file each, in the same layout as
convert.py:

  {"benchmark", "id", "task", "question", "instruction", "options", "answer", "inputs", "language", "meta"}

`options` holds the benchmark's own option list: plain strings, or {label, type, content} where an
option is itself an image (ArchSIBench; its image options are given as URLs). `inputs` are links to the
drawings each question needs; DrawingVQA's drawings are private, so its `inputs` are empty and the
image ids it names are in `meta.images`.

Reads raw/ only (data: nothing downloaded is imported or executed). Writes questions/<benchmark>.jsonl
and prints counts per task. A benchmark with zero questions, or a duplicate id, is a failure (exit 2).

  python convert_drawings.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

BASE = Path(__file__).resolve().parents[1]  # the repo root
RAW, OUT = BASE / "raw", BASE / "questions"


def row(bench: str, id_: str, task: str, question: str, *, instruction: str | None = None,
        options: list | None = None, answer=None, inputs: list | None = None, language: str = "en",
        meta: dict | None = None) -> dict:
    return {"benchmark": bench, "id": id_, "task": task, "question": question, "instruction": instruction,
            "options": options, "answer": answer, "inputs": inputs or [], "language": language,
            "meta": meta or {}}


def drawingvqa() -> list[dict]:
    j = json.loads((RAW / "DrawingVQA/rows.json").read_text(encoding="utf-8-sig"))
    if j.get("num_rows_total") != len(j["rows"]):
        raise SystemExit(f"DrawingVQA: {len(j['rows'])} rows fetched of {j.get('num_rows_total')}")
    out = []
    for r in j["rows"]:
        q = r["row"]
        opts = [f"{k[-1].upper()}: {q[k]}" for k in ("option_a", "option_b", "option_c", "option_d", "option_e") if q.get(k)]
        imgs = [q[k] for k in ("image_name", "image2_name", "image3_name", "image4_name", "image5_name") if q.get(k)]
        out.append(row("DrawingVQA", f"{r['row_idx'] + 1:03d}", f"{q['topic_difficulty']} / {q['question_type']}",
                       q["question"].strip(), options=opts or None, answer=q["answer"],
                       meta={"images": imgs, "images_public": False, "explanation": q.get("explanation"),
                             **{k: q.get(k) for k in ("cv_field", "cv_subfield", "ce_field", "ce_subfield")}}))
    return out


def archsibench() -> list[dict]:
    hf = "https://huggingface.co/datasets/ArchSIBench/ArchSIBench/resolve/main/"
    out = []
    for q in json.loads((RAW / "ArchSIBench/questions.json").read_text(encoding="utf-8-sig")):
        # an image option carries "path" instead of "content"
        opts = [{"label": o["label"], "type": o["type"],
                 "content": hf + quote(o["path"]) if o["type"] == "image" else o["content"]}
                for o in q.get("options") or []]
        # 250 stems carry a "Description" or "Requirement" beside the text: part of the question
        text = q["stem"]["text"].strip()
        for k in ("Description", "Requirement"):
            if q["stem"].get(k):
                text += f"\n{k}: {q['stem'][k].strip()}"
        sub = q.get("sub_task_type") or q.get("sub_task_tye")  # one row spells the key "sub_task_tye"
        out.append(row("ArchSIBench", q["id"], f"{q['task_type']}/{sub}", text,
                       options=opts or None, answer=q["answer"],
                       inputs=[hf + quote(i["path"]) for i in q["stem"].get("images") or []]))
    return out


def mechvqa() -> list[dict]:
    gh = "https://raw.githubusercontent.com/xiaofengShi/MechVQA/main/benchmark_data/"
    lang = {"中文": "zh", "英文": "en"}
    out = []
    path = RAW / "MechVQA/benchmark_data/vqa_benchmark/mechvqa_benchmark.jsonl"
    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        q = json.loads(line)
        user = next(m["content"] for m in q["messages"] if m["role"] == "user")
        ref = next(m["content"] for m in q["messages"] if m["role"] == "assistant")
        md = q["metadata"]
        out.append(row("MechVQA", f"{i:04d}", f"{md['capability']}/{md['subcategory']}", user.strip(), answer=ref,
                       inputs=[gh + quote(p) for p in q["images"]], language=lang.get(md.get("language"), md.get("language")),
                       meta={"difficulty": md.get("difficulty"), "explanation": md.get("explanation"),
                             "qualityscore": q.get("qualityscore")}))
    return out


def designqa() -> list[dict]:
    gh = "https://raw.githubusercontent.com/anniedoris/design_qa/main/dataset/"
    subsets = [  # (csv under dataset/, task name, image folder under dataset/ or None)
        ("rule_extraction/rule_retrieval_qa.csv", "rule extraction: retrieval", None),
        ("rule_extraction/rule_compilation_qa.csv", "rule extraction: compilation", None),
        ("rule_comprehension/rule_definition_qa.csv", "rule comprehension: definition", "rule_comprehension/rule_definition_qa/"),
        ("rule_comprehension/rule_presence_qa.csv", "rule comprehension: presence", "rule_comprehension/rule_presence_qa/"),
        ("rule_compliance/rule_dimension_qa/context/rule_dimension_qa_context.csv", "rule compliance: dimension (context)", "rule_compliance/rule_dimension_qa/context/"),
        ("rule_compliance/rule_dimension_qa/detailed_context/rule_dimension_qa_detailed_context.csv", "rule compliance: dimension (detailed context)", "rule_compliance/rule_dimension_qa/detailed_context/"),
        ("rule_compliance/rule_functional_performance_qa/rule_functional_performance_qa.csv", "rule compliance: functional performance", "rule_compliance/rule_functional_performance_qa/images/"),
    ]
    out = []
    for rel, task, img_dir in subsets:
        short = Path(rel).stem.removeprefix("rule_").removesuffix("_qa")
        for i, q in enumerate(csv.DictReader((RAW / "DesignQA/dataset" / rel).open(encoding="utf-8-sig")), 1):
            img = (q.get("image") or "").strip()
            meta = {k: v for k, v in q.items() if k not in ("question", "ground_truth", "image")}
            meta["needs_rules_pdf"] = True
            if img:
                meta["image_file"] = img
            out.append(row("DesignQA", f"{short}-{i:04d}", task, q["question"].strip(), answer=q["ground_truth"].strip(),
                           inputs=[gh + quote(img_dir + img)] if img and img_dir else [], meta=meta))
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, fn in (("DrawingVQA", drawingvqa), ("ArchSIBench", archsibench), ("MechVQA", mechvqa), ("DesignQA", designqa)):
        rows = fn()
        dup = [k for k, c in Counter(r["id"] for r in rows).items() if c > 1]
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
