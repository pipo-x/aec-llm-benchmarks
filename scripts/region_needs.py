"""Which benchmark questions give the model a picture, is that picture a drawing, and which regions of the
drawing does the question need (the drawn views, legend, notes, title block, revision table, ...)?

  python region_needs.py inputs            # step 1, code only
  python region_needs.py jev [--limit N]   # step 2, Jev (text only, resumable)
  python region_needs.py summary           # step 3, tables

Step 1 is a fact read from each benchmark's own fields: a picture in `inputs`, in `meta.images`, or as an
answer option; a PDF; an IFC model; or text only. No model is involved.
Step 2 sends Jev (TypeSafe, model pinned to jev-1.14.0) ONLY TEXT: the benchmark's description of what the
model is shown, the task name, the question, its options and the expected answer. No image is sent. Jev
judges the kind of picture and, for each region, whether the answer needs it. Its answers are judgments,
not ground truth; the summary reports how many sit near 0.5, and a hand check is reported separately.
Key: TYPESAFE_API_KEY in the environment (never written to these files).

Outputs in analysis/region_needs/: inputs.jsonl, jev.jsonl (one line per question, appended, so a stopped
run resumes), summary.json.

EXCLUDED DIMENSION: what the pictures actually show. Jev never sees them, so a question whose text does not
say where the information sits (e.g. "how many piers are 2'6''?" could be a schedule or the plan) is judged
from wording alone."""

import asyncio
import collections
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
OUT = BASE / "analysis/region_needs"
MODEL = "jev-1.14.0"
LATER = ("CLE", "RedlineBench")  # converted later by question_map/scripts/convert_new.py; not in this study
NEAR = (0.3, 0.7)  # a noul in this band is reported as unsure
DRAWN = ("drawing", "mixed")  # "mixed" = a drawing shown beside CAD views or photos
NAMED = {"title_block": r"title ?block", "legend": r"\blegend", "schedule_table": r"\bschedule|parameter table|参数表",
         "revision_table": r"revision|issuance|issued", "notes": r"\bnotes?\b", "abbreviation_list": r"abbreviation"}

SHOWN = {
    ("AECV-Bench", 1): "One floor-plan image: just the plan of a home (from CubiCasa5K, CVC-FP or the internet), "
                       "no title block.",
    ("AECV-Bench", 2): "One image of an architectural or engineering drawing sheet: plans, elevations, sections, "
                       "often with a title block, notes, legends and schedules.",
    "AEC-Bench": "An AI agent gets a whole construction drawing set as a PDF (many sheets), sometimes with a "
                 "project specification or a submittal, and must inspect the pages.",
    "DrawingVQA": "One image of a real 'Issued for Construction' structural drawing sheet (plans, details, "
                  "schedules, notes, title block, revision history).",
    "ArchSIBench": "Architectural pictures: floor plans, sections and axonometric diagrams, some with marked "
                   "points; for some tasks photos or renders of real spaces, or several layout options as "
                   "pictures.",
    "MechVQA": "One mechanical engineering drawing image: part or assembly drawings with views, dimensions, "
               "and often a title block, parts list, parameter table and technical requirements.",
    "DesignQA": "The Formula SAE competition rules document (PDF text), plus one image: a CAD view of the race "
                "car with a part highlighted, an engineering drawing of a part with dimensions, or a plot.",
}

KIND = {
    "drawing": "A technical drawing made of lines, symbols and text: a plan, section, elevation, detail, "
               "schematic, or an engineering part or assembly drawing.",
    "cad_view": "A 3D CAD view or shaded model of an object, not a 2D drawing.",
    "photo_or_render": "A photo or realistic render of a real space or object.",
    "chart": "A chart, graph or plot of data.",
    "mixed": "Several pictures of different kinds, for example one drawing and several photos.",
    "unclear": "The text does not show what kind of picture it is.",
}

REGIONS = {
    "drawing_view": "the drawn views themselves (plans, sections, elevations, details, schematics or part "
                    "views), including the dimensions, room names, tags, callouts and labels written on them",
    "legend": "a legend or symbol key: a list that explains what each symbol, line type or hatch means",
    "notes": "the general notes, keynotes or technical-requirement text blocks on the sheet",
    "title_block": "the title block: the box with the project or part name, sheet number and title, scale, "
                   "date, firm, consultants, drafter and approvals",
    "revision_table": "the revision history or issue list: the table of revisions or issues with their dates",
    "schedule_table": "a schedule or data table drawn on the sheet, such as a door, window, footing or column "
                      "schedule, a parts list, or a parameter table",
    "abbreviation_list": "a list of abbreviations and what they stand for",
    "sheet_index": "a list or index of the drawings in the set (sheet numbers and titles)",
    "sheet_layout": "the arrangement of the whole sheet: where the blocks, views or tables sit on the page "
                    "relative to each other",
    "other_sheets": "other sheets or pages of the drawing set, besides the one sheet being asked about",
    "other_document": "a document that is not a drawing, such as a specification, a rules document or a "
                      "submittal",
}


def load(name: str) -> list[dict]:
    return [json.loads(x) for x in (BASE / "questions" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def input_kind(r: dict) -> str:
    ins = [i for i in (r.get("inputs") or []) if isinstance(i, str)]
    opt_pics = [o for o in (r.get("options") or []) if isinstance(o, dict) and o.get("type") == "image"] \
        if isinstance(r.get("options"), list) else []
    if any(i.lower().split("?")[0].endswith((".png", ".jpg", ".jpeg")) for i in ins) or \
            (r.get("meta") or {}).get("images") or opt_pics:
        return "picture"
    if any(i.lower().endswith(".pdf") for i in ins):
        return "pdf"
    if (r.get("meta") or {}).get("needs_rules_pdf"):
        return "pdf, not a drawing"  # DesignQA's rules document
    if any(i.lower().endswith(".ifc") for i in ins):
        return "ifc"
    return "text only"


def step_inputs() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, table = [], collections.Counter()
    for p in sorted((BASE / "questions").glob("*.jsonl")):
        if p.stem in LATER:
            print(f"  {p.name}: added after this study, skipped")
            continue
        for r in load(p.stem):
            k = input_kind(r)
            pics = len([i for i in r.get("inputs") or [] if isinstance(i, str) and not i.lower().endswith((".pdf", ".ifc", ".json"))]) \
                + len((r.get("meta") or {}).get("images") or []) \
                + len([o for o in (r.get("options") or []) if isinstance(o, dict) and o.get("type") == "image"])
            rows.append({"benchmark": r["benchmark"], "id": r["id"], "task": r["task"], "input": k, "pictures": pics,
                         "pictures_public": (r.get("meta") or {}).get("images_public", True)})
            table[(r["benchmark"], k)] += 1
    with (OUT / "inputs.jsonl").open("w", encoding="utf-8") as f:
        for x in rows:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for (b, k), n in sorted(table.items()):
        print(f"  {b:17} {k:10} {n:6}")
    print(f"{len(rows)} questions")
    return 0 if rows else 2


def state_for(r: dict) -> dict:
    b = r["benchmark"]
    shown = SHOWN[(b, r["meta"]["use_case"])] if b == "AECV-Bench" else SHOWN[b]
    opts = r.get("options")
    if isinstance(opts, list):
        opts = [f"{o.get('label', '')}: [picture]" if isinstance(o, dict) and o.get("type") == "image"
                else (f"{o.get('label', '')}: {o.get('content', '')}" if isinstance(o, dict) else str(o)) for o in opts]
    ans = r["answer"] if isinstance(r["answer"], str) else json.dumps(r["answer"], ensure_ascii=False)
    s = {"benchmark": b, "what_the_model_is_shown": shown, "task": r["task"],
         "question": r["question"][:6000], "expected_answer": (ans or "")[:1500]}
    if opts:
        s["answer_options"] = opts
    return s


def questions():
    from typesafe_sdk import Choice, Noul, NoulCriteria
    q = {"picture_kind": Choice(
        instructions="Judging from `what_the_model_is_shown`, `task`, `question` and `answer_options`, what kind "
                     "of picture does the model look at to answer `question`?",
        criteria=KIND)}
    for key, desc in REGIONS.items():
        q[f"needs_{key}"] = Noul(
            instructions=f"Suppose the model is shown a drawing sheet. To answer `question` correctly (the "
                         f"correct answer is `expected_answer`), must it read {desc}?",
            criteria=NoulCriteria(true=f"Some information needed for the correct answer is found in {desc}.",
                                  false=f"The correct answer can be reached without looking at {desc}."))
    q["needs_no_picture"] = Noul(
        instructions="Can `question` be answered correctly (the correct answer is `expected_answer`) without "
                     "looking at any picture, from general knowledge or the text of the question alone?",
        criteria=NoulCriteria(true="The text and general knowledge are enough; the picture adds nothing needed.",
                              false="Something needed for the correct answer is only in the picture."))
    return q


async def step_jev(limit: int | None) -> int:
    from typesafe_sdk import AsyncTypeSafeClient
    OUT.mkdir(parents=True, exist_ok=True)
    done_path = OUT / "jev.jsonl"
    done = set()
    if done_path.exists():
        done = {(x["benchmark"], x["id"]) for x in map(json.loads, done_path.read_text(encoding="utf-8").splitlines())}
    todo = []
    for name in ("AECV-Bench", "DrawingVQA", "AEC-Bench", "MechVQA", "DesignQA", "ArchSIBench"):
        for r in load(name):
            if input_kind(r) in ("picture", "pdf") and (r["benchmark"], r["id"]) not in done:
                todo.append(r)
    if limit:
        # a spread for a pilot: the first N of each benchmark
        per = collections.defaultdict(list)
        for r in todo:
            per[r["benchmark"]].append(r)
        todo = [r for rs in per.values() for r in rs[:limit]]
    print(f"to ask: {len(todo)} (already done {len(done)})")
    if not todo:
        return 0 if done else 2
    qs = questions()
    sem = asyncio.Semaphore(8)
    lock = asyncio.Lock()
    tokens = [0]
    fails = []

    async with AsyncTypeSafeClient(model=MODEL) as client:
        async def one(r: dict) -> None:
            async with sem:
                try:
                    res = await client.system_one(state=state_for(r), questions=qs)
                except Exception as e:  # noqa: BLE001 - recorded and reported, the run goes on
                    fails.append((r["benchmark"], r["id"], repr(e)[:200]))
                    return
            ch = res.choices["picture_kind"]
            line = {"benchmark": r["benchmark"], "id": r["id"], "task": r["task"], "model": res.model,
                    "picture_kind": ch.choice, "picture_kind_p": {k: round(v, 3) for k, v in ch.probabilities.items()},
                    "picture_kind_conf": round(ch.confidence, 3),
                    "needs": {k.removeprefix("needs_"): round(v.noul, 3) for k, v in res.nouls.items()},
                    "input_tokens": res.usage.input_tokens}
            async with lock:
                tokens[0] += res.usage.input_tokens
                with done_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(line, ensure_ascii=False) + "\n")

        await asyncio.gather(*(one(r) for r in todo))
    print(f"asked {len(todo) - len(fails)}, failed {len(fails)}, input tokens {tokens[0]:,} "
          f"(about ${tokens[0] * 0.042 / 1e6:.2f})")
    for f in fails[:10]:
        print("  FAIL", f)
    return 1 if fails else 0


BLOCKS = ["legend", "notes", "title_block", "revision_table", "schedule_table", "abbreviation_list", "sheet_index"]


def category(r: dict) -> str:
    n = r["needs"]
    if n["other_sheets"] > 0.5 or n["other_document"] > 0.5:
        return "beyond this sheet"
    blocks = [g for g in BLOCKS if n[g] > 0.5]
    view = n["drawing_view"] > 0.5
    if view and not blocks:
        return "drawing view only"
    if not view and len(blocks) == 1:
        return f"only the {blocks[0]}"
    if view and blocks:
        return "drawing view + " + " + ".join(blocks)
    if blocks:
        return " + ".join(blocks)
    return "no region above 0.5"


def step_summary() -> int:
    rows = [json.loads(x) for x in (OUT / "jev.jsonl").read_text(encoding="utf-8").splitlines()]
    if not rows:
        print("no Jev answers")
        return 2
    regs = list(REGIONS)
    out = {"model": sorted({r["model"] for r in rows}), "benchmarks": {}}
    for b in sorted({r["benchmark"] for r in rows}):
        rs = [r for r in rows if r["benchmark"] == b]
        kinds = collections.Counter(r["picture_kind"] for r in rs)
        dr = [r for r in rs if r["picture_kind"] in DRAWN]
        need = {g: sum(r["needs"][g] > 0.5 for r in dr) for g in regs}
        unsure = sum(any(NEAR[0] < r["needs"][g] < NEAR[1] for g in regs) for r in dr)
        nreg = collections.Counter(min(sum(r["needs"][g] > 0.5 for g in regs), 3) for r in dr)
        only = collections.Counter("+".join(g for g in regs if r["needs"][g] > 0.5) or "(none)" for r in dr)
        by_task = {}
        for t in sorted({r["task"] for r in dr}):
            tr = [r for r in dr if r["task"] == t]
            by_task[t] = {"n": len(tr), **{g: sum(r["needs"][g] > 0.5 for r in tr) for g in regs}}
        out["benchmarks"][b] = {"asked": len(rs), "picture_kind": dict(kinds), "drawing": len(dr),
                                "needs_region": need, "regions_needed_count": {str(k): v for k, v in sorted(nreg.items())},
                                "region_sets": dict(only.most_common(12)), "unsure_any_region": unsure,
                                "no_picture_needed": sum(r["needs"]["no_picture"] > 0.5 for r in rs),
                                "by_task": by_task}
        print(f"## {b}: asked {len(rs)}, kinds {dict(kinds)}")
        print("   needs: " + ", ".join(f"{g} {need[g]}" for g in regs if need[g]))
        print(f"   regions per question {dict(sorted(nreg.items()))}; unsure {unsure}")
        print(f"   top sets {only.most_common(6)}")
    # one plain category per drawing question. sheet_layout is left out of the region set: in the hand
    # check Jev added it 6 times where the checker did not, and it is "look at the whole page", not a crop
    cats = {}
    for b in sorted({r["benchmark"] for r in rows}):
        c = collections.Counter(category(r) for r in rows if r["benchmark"] == b and r["picture_kind"] in DRAWN)
        cats[b] = dict(c.most_common())
        print(f"## {b} categories: {cats[b]}")
    out["categories"] = cats
    # cross-check: a question that NAMES a region should be judged to need it
    qtext = {(r["benchmark"], r["id"]): r["question"] for name in {x["benchmark"] for x in rows} for r in load(name)}
    named = {}
    for g, pat in NAMED.items():
        hit = [r for r in rows if r["picture_kind"] in DRAWN and re.search(pat, qtext[(r["benchmark"], r["id"])], re.I)
               and r["benchmark"] != "AEC-Bench"]  # its long agent prompts list every block in passing
        named[g] = {"named": len(hit), "jev_says_needed": sum(r["needs"][g] > 0.5 for r in hit)}
        print(f"   named {g}: {named[g]}")
    out["named_in_question"] = named
    (OUT / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


def main() -> int:
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "inputs":
        return step_inputs()
    if step == "jev":
        lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
        return asyncio.run(step_jev(lim))
    if step == "summary":
        return step_summary()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
