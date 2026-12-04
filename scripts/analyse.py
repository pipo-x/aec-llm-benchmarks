"""Analysis of the questions in questions/*.jsonl: what each benchmark asks, how its prompts are written,
how its answers can be graded, quality problems, and how much of it is about finding graphical
elements (symbols, tags, doors, windows) on drawings.

  python analyse.py        writes analysis/stats.json and prints a summary

Every number is computed from the files; the mapping of task labels to capabilities (CAPABILITY) is a
judgement, written out below so it can be argued with.

EXCLUDED DIMENSION: the drawings themselves (only question and answer text, task labels and input
links are read) and how hard a question really is for a model (no model is run)."""

from __future__ import annotations

import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
Q, OUT = BASE / "questions", BASE / "analysis"

# what the model is given, and whether it is a single call or an agent (from each paper / README)
SETUP = {
    "AECBench": ("text", "LLM"), "AECV-Bench": ("drawing image", "LLM"), "AEC-Bench": ("PDF sets + specs", "agent"),
    "CEQuest": ("text", "LLM"), "DrafterBench": ("text (PDF edit as code)", "agent (tool calls)"),
    "IFC-Bench": ("IFC model", "LLM or agent"), "LLM-BEM-Engineer": ("text", "LLM"),
    "DrawingVQA": ("drawing image (private)", "LLM"), "ArchSIBench": ("drawing / render image", "LLM"),
    "MechVQA": ("mechanical drawing image", "LLM"), "DesignQA": ("rules PDF + CAD image", "LLM"),
}
DRAWING = ["AECV-Bench", "AEC-Bench", "DrawingVQA", "ArchSIBench", "MechVQA", "DesignQA"]
CAPS = ["knowledge", "read text", "find / count elements", "spatial", "interpret", "cross-reference",
        "calculate", "check (rules, errors)", "design judgement", "generate / edit", "query a BIM model"]

AECBENCH_CAP = {
    "1-1": "knowledge", "1-2": "knowledge", "1-3": "knowledge", "2-1": "knowledge", "2-2": "knowledge",
    "2-3": "knowledge", "3-1": "design judgement", "3-2": "design judgement", "3-3": "design judgement",
    "4-1": "calculate", "4-2": "calculate", "4-3": "calculate", "4-4": "calculate",
    "5-1-1": "knowledge", "5-1-2": "generate / edit", "5-1-3": "check (rules, errors)",
    "5-1-4": "check (rules, errors)", "5-1-5": "read text", "5-2-1": "design judgement",
    "5-2-2": "design judgement", "5-3-1": "design judgement", "5-3-2": "generate / edit",
    "5-3-3": "cross-reference",
}
TEXTISH_COUNT = re.compile(r"schedule|consultant|abbreviation|sheet|firm|legend entr", re.I)
CALC = re.compile(r"\d.*(cost|how many|amount|figure|calculat|total|cubic|square|yard|feet|ft|\$)|"
                  r"(cost|how many|amount|figure|calculat|total).*\d", re.I)


def capability(r: dict) -> str:
    b, t, q, m = r["benchmark"], r["task"], r["question"], r["meta"]
    if b == "AECBench":
        return AECBENCH_CAP[m["task_id"]]
    if b == "AECV-Bench":
        if t.startswith("object counting"):
            return "find / count elements"
        kind = t.split(":")[0]
        if kind == "ocr":
            return "read text"
        if kind == "counting":
            return "read text" if TEXTISH_COUNT.search(q) else "find / count elements"
        return "spatial"
    if b == "AEC-Bench":
        return "check (rules, errors)" if ("submittal" in t or "technical-review" in t) else "cross-reference"
    if b == "CEQuest":
        return "calculate" if CALC.search(q) else "knowledge"
    if b in ("DrafterBench", "LLM-BEM-Engineer"):
        return "generate / edit"
    if b == "IFC-Bench":
        return "query a BIM model"
    if b == "DrawingVQA":
        ce, cvs = m.get("ce_field") or [], m.get("cv_subfield") or []
        if "qto" in ce:
            return "calculate"
        if "compliance" in ce:
            return "check (rules, errors)"
        if "element_identification" in ce or "counting" in cvs or "couting" in cvs:
            return "find / count elements"
        if "dimensional_reasoning_and_relationship" in ce:
            return "spatial"
        if "ocr" in (m.get("cv_field") or []) and "textual" in cvs and "semantic_understanding" not in ce:
            return "read text"
        return "interpret"
    if b == "ArchSIBench":
        return "design judgement" if t.startswith("Configuration") else "spatial"
    if b == "MechVQA":
        sub = t.split("/", 1)[1]
        return {"Dimension & Annotation": "read text", "Text & Table": "read text",
                "Identification & Counting": "find / count elements", "Item Localization": "find / count elements",
                "Geometric Calculation": "calculate", "Projection & Multi-view": "spatial",
                "Structure Understanding": "interpret", "Assembly Relationship": "interpret",
                "Anomaly Detection": "check (rules, errors)", "Consistency Judgment": "check (rules, errors)"}[sub]
    if b == "DesignQA":
        if t.startswith("rule extraction"):
            return "read text"
        if t.startswith("rule comprehension"):
            return "find / count elements"
        return "check (rules, errors)"
    raise KeyError(b)


LETTER = re.compile(r"^\s*(\[正确答案\]\s*)?([A-F](\s*[,，、]\s*[A-F])*)\s*(<eoa>)?\s*$")
NUMBER = re.compile(r"^\s*[-+]?\$?\d[\d,]*(\.\d+)?\s*(%|[a-zA-Z²³°/]{0,6}\.?)\s*$")
WORDNUM = re.compile(r"^\s*(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b", re.I)
TF = re.compile(r"^\s*(true|false|yes|no|是|否|正确|错误)\s*\.?\s*$", re.I)


def answer_type(r: dict) -> str:
    a = r["answer"]
    if a is None:
        return "none"
    if isinstance(a, (dict, list)):
        return "structured (JSON)"
    s = str(a).strip()
    if LETTER.match(s) and (r["options"] or re.search(r"(^|\n)\s*[A-D]\s*[:.：、]", r["question"]) or r["benchmark"] == "AECBench"):
        return "option letter"
    if TF.match(s):
        return "yes / no"
    if re.search(r"^\s*(import |from \w+ import|def )", s):
        return "code"
    if NUMBER.match(s) or (WORDNUM.match(s) and len(s.split()) <= 4):
        return "number"
    n = len(s.split()) if r["language"] == "en" else len(s) / 2
    return "short text" if n <= 12 else "long text"


AUTO = {"option letter", "yes / no", "number", "structured (JSON)"}


def n_options(r: dict) -> int | None:
    if r["options"]:
        return len(r["options"])
    if r["benchmark"] == "AECBench":
        k = len(set(re.findall(r"(?:^|\n)\s*([A-F])\s*[:.：、]", r["question"])))
        return k or None
    return None


def length(r: dict) -> tuple[str, int]:
    q = r["question"]
    if r["language"] == "zh":
        return "zh chars", len(re.sub(r"\s", "", q))
    return "en words", len(q.split())


def skeleton(q: str) -> str:
    s = q.lower()
    s = re.sub(r"[\"“”'‘’`].*?[\"“”'‘’`]", "Q", s)
    s = re.sub(r"\d+([.,]\d+)*", "#", s)
    s = re.sub(r"\b[a-z]*\d[a-z0-9]*\b", "#", s)
    return re.sub(r"\s+", " ", s).strip()


FORMAT = re.compile(r"answer (just |only )?with|return only|only the json|json|exact fields|严格按照|格式|<eoa>|"
                    r"answer with only|nothing else|no other words|one word|single letter|write your findings", re.I)
WHERE = re.compile(r"\b(lower|upper|top|bottom) (left|right)\b|\bpage \d+|\btitle ?block\b|\bon the (left|right)\b|"
                   r"\bsheet [A-Z]?-?\d|\bdetail \d+\b", re.I)
ELEMENT = re.compile(r"\b(symbol|legend|tag|callout|call-out|marker|bubble|keynote|hatch|arrow|north arrow|"
                     r"door|window|stair|column|grid line|toilet|sink|fixture|outlet|receptacle|sprinkler|"
                     r"detector|valve|diffuser|duct|pipe|camera|panel|footing|beam|rebar|parking)s?\b", re.I)
COUNTQ = re.compile(r"\bhow many\b|\bcount\b|\bnumber of\b|数量|多少个", re.I)
WHERE_ASK = re.compile(r"\bwhere\b|\blocat(e|ed|ion)\b|\bposition\b|\bcoordinates?\b|\bbounding box\b|\bbbox\b", re.I)
TRADES = {
    "architectural": r"floor plan|room|bedroom|kitchen|door|window|elevation|partition|millwork|ceiling|roof",
    "structural": r"beam|column|footing|slab|rebar|foundation|joist|steel|concrete|grade ?beam|structural",
    "mechanical / HVAC": r"hvac|duct|ahu|mechanical|ventilat|exhaust fan|chiller|heat pump|unit heater|diffuser",
    "electrical": r"electrical|lighting|panelboard|panel ?board|receptacle|outlet|switchgear|sccr|cybersecurity",
    "plumbing / hydraulic": r"plumbing|pipe|drain|water heater|sanitary|domestic water|tank",
    "fire": r"\bfire\b|sprinkler|smoke|alarm|fire rating",
    "site / civil / landscape": r"site plan|grading|road|parking|landscape|civil|paving",
}


def main() -> int:
    OUT.mkdir(exist_ok=True)
    stats: dict = {"benchmarks": {}, "capability_by_benchmark": {}, "drawing_focus": {}, "trades": {},
                   "aec_bench_defects": {}, "examples_of_problems": defaultdict(list)}
    allrows: list[dict] = []
    for p in sorted(Q.glob("*.jsonl")):
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if not rows:
            print(f"{p.name}: EMPTY")
            return 2
        b = rows[0]["benchmark"]
        if b not in SETUP:  # files added later by question_map/scripts/convert_new.py are outside this audit
            print(f"{p.name}: not one of the {len(SETUP)} audited benchmarks, skipped")
            continue
        allrows += rows
        at = Counter(answer_type(r) for r in rows)
        lens = defaultdict(list)
        for r in rows:
            u, v = length(r)
            lens[u].append(v)
        opts = [k for r in rows if answer_type(r) == "option letter" and (k := n_options(r))]
        letters = Counter(LETTER.match(str(r["answer"]).strip()).group(2).replace(" ", "")
                          for r in rows if answer_type(r) == "option letter")
        single = {k: v for k, v in letters.items() if len(k) == 1}
        skel = Counter(skeleton(r["question"]) for r in rows)
        top_skel = skel.most_common(1)[0]
        # a repeat = same question text, same options and same drawing (inputs, or DrawingVQA's private image
        # ids); a conflict = a repeat whose reference answers differ
        same = defaultdict(list)
        for r in rows:
            key = (re.sub(r"\s+", " ", r["question"]).strip(), tuple(r["inputs"]),
                   json.dumps(r["options"], ensure_ascii=False), tuple(r["meta"].get("images") or []))
            same[key].append(r)
        dups = sum(len(v) - 1 for v in same.values() if len(v) > 1)
        conflicts = [v for v in same.values() if len(v) > 1 and len({json.dumps(x["answer"], ensure_ascii=False) for x in v}) > 1]
        for v in conflicts[:3]:
            stats["examples_of_problems"][b].append({"kind": "same question, different answers", "ids": [x["id"] for x in v][:4]})
        repeats_by_task = Counter()
        seen: set = set()
        for r in rows:
            key = (re.sub(r"\s+", " ", r["question"]).strip(), tuple(r["inputs"]),
                   json.dumps(r["options"], ensure_ascii=False), tuple(r["meta"].get("images") or []))
            if key in seen:
                repeats_by_task[r["task"]] += 1
            seen.add(key)
        # an option-letter answer naming an option the question does not have
        bad_letter = [r["id"] for r in rows if answer_type(r) == "option letter" and (k := n_options(r))
                      and any(ord(c) - 64 > k for c in LETTER.match(str(r["answer"]).strip()).group(2) if c.isalpha())]
        for i in bad_letter[:5]:
            stats["examples_of_problems"][b].append({"kind": "answer letter beyond the options", "ids": [i]})
        caps = Counter(capability(r) for r in rows)
        stats["capability_by_benchmark"][b] = dict(caps)
        stats["benchmarks"][b] = {
            "questions": len(rows),
            "given": SETUP[b][0], "setup": SETUP[b][1],
            "languages": dict(Counter(r["language"] for r in rows)),
            "tasks": len(Counter(r["task"] for r in rows)),
            "answer_types": dict(at),
            "auto_gradable_share": round(sum(v for k, v in at.items() if k in AUTO) / len(rows), 3),
            "length": {u: {"median": st.median(v), "p90": sorted(v)[int(0.9 * (len(v) - 1))], "max": max(v)} for u, v in lens.items()},
            "instruction_share": round(sum(1 for r in rows if r["instruction"]) / len(rows), 3),
            "format_rule_share": round(sum(1 for r in rows if FORMAT.search(r["question"] + (r["instruction"] or ""))) / len(rows), 3),
            "options": {"questions": len(opts), "mean_options": round(st.mean(opts), 2) if opts else None,
                        "chance": round(st.mean(1 / k for k in opts), 3) if opts else None},
            "answer_letters": dict(sorted(letters.items())),
            "top_letter_share": round(max(single.values()) / sum(single.values()), 3) if single else None,
            "multi_letter_answers": sum(v for k, v in letters.items() if len(k) > 1),
            "distinct_skeleton_share": round(len(skel) / len(rows), 3),
            "commonest_skeleton": {"count": top_skel[1], "text": top_skel[0][:160]},
            "duplicates": dups, "conflicting_duplicates": len(conflicts),
            "repeats_by_task": dict(repeats_by_task.most_common()),
            "answer_letter_beyond_options": len(bad_letter),
            "with_inputs": sum(1 for r in rows if r["inputs"]),
        }
        if b in DRAWING:
            en = [r for r in rows if r["language"] == "en"]
            stats["drawing_focus"][b] = {
                "english_questions": len(en),
                "names_an_element": sum(1 for r in en if ELEMENT.search(r["question"])),
                "asks_to_count": sum(1 for r in en if COUNTQ.search(r["question"])),
                "asks_where": sum(1 for r in en if WHERE_ASK.search(r["question"])),
                "gives_a_location_hint": sum(1 for r in en if WHERE.search(r["question"])),
                "answer_is_a_box": 0,  # written by hand after reading each answer format; not computed
                "find_count_capability": caps.get("find / count elements", 0),
            }
            stats["trades"][b] = {k: sum(1 for r in en if re.search(v, r["question"] + " " + r["id"] + " " + r["task"], re.I))
                                  for k, v in TRADES.items()}
            stats["trades"][b]["english_questions"] = len(en)
        if b == "AEC-Bench":
            stats["aec_bench_defects"] = dict(Counter(d.get("defect_type") for r in rows
                                                      for d in (r["answer"].get("defects") or []) if isinstance(d, dict)).most_common())
            stats["aec_bench_difficulty"] = dict(Counter(r["meta"].get("difficulty") for r in rows))
    # benchmark-specific checks
    aecv = [r for r in allrows if r["benchmark"] == "AECV-Bench"]
    bb = [r["meta"]["bbox"] for r in aecv if "bbox" in r["meta"]]
    stats["aecv_bbox"] = {"ocr_questions_with_bbox_field": len(bb),
                          "placeholders": sum(1 for x in bb if any(isinstance(v, str) and v.startswith("<") for v in x or []))}
    counts = [r["answer"] for r in aecv if r["task"].startswith("object counting")]
    stats["aecv_counts"] = {k: {"min": min(c[k] for c in counts if isinstance(c.get(k), int)),
                                "median": st.median(c[k] for c in counts if isinstance(c.get(k), int)),
                                "max": max(c[k] for c in counts if isinstance(c.get(k), int)),
                                "not_numeric": sum(1 for c in counts if not isinstance(c.get(k), int))}
                            for k in ("Door", "Window", "Space", "Bedroom", "Toilet")}
    dv = [r for r in allrows if r["benchmark"] == "DrawingVQA"]
    stats["drawingvqa_levels"] = dict(Counter(r["task"].split(" / ")[0] for r in dv))
    stats["drawingvqa_placeholder"] = sum(1 for r in dv if "<image_name>" in r["question"])
    arch = [r for r in allrows if r["benchmark"] == "ArchSIBench"]
    stats["archsibench_image_option_questions"] = sum(1 for r in arch if any(isinstance(o, dict) and o["type"] == "image" for o in r["options"] or []))
    total = Counter()
    for c in stats["capability_by_benchmark"].values():
        total.update(c)
    stats["capability_total"] = dict(total)
    stats["total_questions"] = len(allrows)
    stats["examples_of_problems"] = dict(stats["examples_of_problems"])
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    # summary
    print(f"{len(allrows)} questions in {len(stats['benchmarks'])} benchmarks\n")
    print(f"{'benchmark':18} {'n':>6} {'auto':>5} {'opts':>5} {'chance':>6} {'topL':>5} {'skel':>5} {'dup':>4} {'conf':>4}  length")
    for b, s in stats["benchmarks"].items():
        o = s["options"]
        ln = "; ".join(f"{u} med {v['median']} p90 {v['p90']}" for u, v in s["length"].items())
        print(f"{b:18} {s['questions']:6d} {s['auto_gradable_share']:5.2f} {o['questions']:5d} {o['chance'] or 0:6.2f} "
              f"{s['top_letter_share'] or 0:5.2f} {s['distinct_skeleton_share']:5.2f} {s['duplicates']:4d} {s['conflicting_duplicates']:4d}  {ln}")
    print("\nanswer types:")
    for b, s in stats["benchmarks"].items():
        print(f"  {b:18} {s['answer_types']}  letters {s['answer_letters']}")
    print("\ncapabilities:")
    for b, c in stats["capability_by_benchmark"].items():
        print(f"  {b:18} " + ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1])))
    print("\ndrawing focus (English questions):")
    for b, d in stats["drawing_focus"].items():
        print(f"  {b:12} {d}")
    print("\ntrades:")
    for b, d in stats["trades"].items():
        print(f"  {b:12} {d}")
    print("\nAEC-Bench defects:", stats["aec_bench_defects"])
    print("AECV bbox:", stats["aecv_bbox"], "\nAECV counts:", stats["aecv_counts"])
    print("DrawingVQA levels:", stats["drawingvqa_levels"], "placeholder:", stats["drawingvqa_placeholder"])
    print("ArchSIBench questions with image options:", stats["archsibench_image_option_questions"])
    print("commonest skeletons:")
    for b, s in stats["benchmarks"].items():
        print(f"  {b:18} x{s['commonest_skeleton']['count']}: {s['commonest_skeleton']['text'][:110]}")
    print("problems:", stats["examples_of_problems"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
