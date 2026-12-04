"""Tag every kept benchmark question on the dimensions in ../DIMENSIONS.md with Jev (TypeSafe), TEXT ONLY.

  python question_map/scripts/tag_jev.py pool                 # step 1, code only
  python question_map/scripts/tag_jev.py jev [--limit N]       # step 2, Jev (resumable)
  python question_map/scripts/tag_jev.py reask                 # step 3, 100 asked again
  python question_map/scripts/tag_jev.py cost                  # tokens and dollars so far

Key: TYPESAFE_API_KEY in the environment (never written to these files). Model pinned to jev-1.14.0.

Outputs in question_map/data/:
- pool.jsonl: one line per kept question, with the facts (A1 input, A2 answer form) and the exact state sent.
- jev_raw.jsonl: Jev's full answers (every probability) per question, with the model, tokens, time and the hash of
  the question wording (QSET). Appended, so a stopped run resumes. KEPT for later analysis; never rewritten.
- jev_reask.jsonl: the same for the 100 re-asked questions.

EXCLUDED DIMENSION: the pictures. Jev never sees an image, so tags come from what the question and its expected
answer say. A question whose text does not reveal where the answer sits is judged from wording alone."""

import asyncio
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # the repo root
OUT = BASE / "question_map/data"
MODEL = "jev-1.14.0"
PRICE_PER_TOKEN = 0.042 / 1e6
COST_CAP = 5.0

TIERS = {"AECV-Bench": "core", "AEC-Bench": "core", "DrawingVQA": "core", "ArchSIBench": "core",
         "MechVQA": "related", "DesignQA": "related", "BlueprintSymVL": "related",
         "IFC-Bench": "aec_not_drawing", "DrafterBench": "aec_not_drawing", "CEQuest": "aec_not_drawing",
         "LLM-BEM-Engineer": "aec_not_drawing", "CLE": "core", "RedlineBench": "core"}

SHOWN = {
    ("AECV-Bench", 1): "One floor-plan image of a home (from CubiCasa5K, CVC-FP or the internet), no title block. The "
                       "task is to count doors, windows, bedrooms, toilets and spaces on the plan.",
    ("AECV-Bench", 2): "One image of an architectural or engineering drawing sheet: plans, elevations, sections, "
                       "often with a title block, notes, legends and schedules.",
    "AEC-Bench": "An AI agent gets a whole construction drawing set as a PDF (many sheets), sometimes with a project "
                 "specification or a product submittal, and must inspect the pages and report its findings.",
    "DrawingVQA": "One image of a real 'Issued for Construction' structural drawing sheet (plans, details, schedules, "
                  "notes, title block, revision history).",
    "ArchSIBench": "Architectural pictures: floor plans, sections and axonometric diagrams, some with marked points; "
                   "for some tasks photos or renders of real spaces, or several layout options shown as pictures.",
    "MechVQA": "One mechanical engineering drawing image: part or assembly drawings with views, dimensions, and "
               "often a title block, parts list, parameter table and technical requirements.",
    "DesignQA": "The Formula SAE competition rules document (as text), plus for some questions one image: a CAD view "
                "of the race car with a part highlighted, an engineering drawing of a part with dimensions, or a plot.",
    "BlueprintSymVL": "One crop of a piping and instrumentation diagram (P&ID) with many symbols, plus one small "
                      "example image of the symbol to look for.",
    "IFC-Bench": "An IFC (BIM) model of a building, which the solver can query: its elements, their properties, "
                 "materials, quantities and spatial structure (sites, buildings, storeys, spaces).",
    "DrafterBench": "A text instruction to change a construction drawing PDF. The solver does not see the drawing; "
                    "it writes Python code that calls a drawing-editing library to make the change.",
    "CEQuest": "Text only: a question about construction drawings, symbols or building practice, with options.",
    "LLM-BEM-Engineer": "Text only: a description of a building. The solver must write a building energy simulation "
                        "model (an EnergyPlus input) for it.",
    "CLE": "An AI agent gets real US construction drawing documents (PDF sheets, sometimes a whole set) in a "
           "workspace with tools, and must answer, trace regions or walls on the plan, locate every instance of a "
           "symbol, or produce a quantity estimate.",
    "RedlineBench": "An AI model gets a real 34-sheet residential drawing set and its specification booklet (PDFs) "
                    "with errors seeded in, and must review them and list every error it finds. Each item here is "
                    "one seeded error; the question is whether the review finds it.",
}

INPUT = {"AEC-Bench": "drawing-set PDF", "DrawingVQA": "one drawing image", "MechVQA": "one drawing image",
         "BlueprintSymVL": "drawing image + example symbol", "IFC-Bench": "IFC model",
         "DrafterBench": "text only (writes edit code)", "CEQuest": "text only",
         "LLM-BEM-Engineer": "text only (writes simulation model)", "CLE": "drawing-set PDF",
         "RedlineBench": "drawing-set PDF + specification"}


def load(name: str, folder: str = "questions") -> list[dict]:
    return [json.loads(x) for x in (BASE / folder / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def input_of(r: dict) -> str:
    b = r["benchmark"]
    if b in INPUT:
        return INPUT[b]
    if b == "AECV-Bench":
        return "one drawing image"
    if b == "DesignQA":
        return "non-drawing document + image" if r.get("inputs") else "non-drawing document"
    if b == "ArchSIBench":
        opt_pics = any(isinstance(o, dict) and o.get("type") == "image" for o in r.get("options") or [])
        return "picture options" if opt_pics else "one picture (plan, section, photo or render)"
    raise SystemExit(f"no input rule for {b}")


def answer_form(r: dict) -> str:
    b, a = r["benchmark"], r.get("answer")
    if b == "DrafterBench":
        return "code that edits a drawing"
    if b == "LLM-BEM-Engineer":
        return "simulation model"
    if b == "AEC-Bench":
        return "structured report"
    if b == "RedlineBench":
        return "review findings"
    if b == "CLE":
        fam = r["meta"]["family"]
        return {"area-extraction": "traced geometry", "wall-extraction": "traced geometry",
                "image-search": "symbol positions", "e2e": "quantity estimate"}.get(fam, "short text")
    if r.get("options"):
        return "option"
    if isinstance(a, (int, float)) or (isinstance(a, str) and re.fullmatch(r"\s*-?[\d.,]+\s*", a or "")):
        return "number"
    if isinstance(a, list):
        return "list"
    if isinstance(a, dict):
        return "several numbers" if all(isinstance(v, (int, float)) for v in a.values()) else "structured report"
    return "short text" if len(str(a)) < 60 else "long text"


def state_for(r: dict) -> dict:
    b = r["benchmark"]
    shown = SHOWN[(b, r["meta"]["use_case"])] if b == "AECV-Bench" else SHOWN[b]
    opts = r.get("options")
    if isinstance(opts, list):
        opts = [f"{o.get('label', '')}: [picture]" if isinstance(o, dict) and o.get("type") == "image"
                else (f"{o.get('label', '')}: {o.get('content', '')}" if isinstance(o, dict) else str(o)) for o in opts]
    a = r.get("answer")
    ans = a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)
    if a is None or ans in ("None", "", "null"):  # LLM-BEM-Engineer publishes no answer key
        ans = "(this benchmark publishes no answer key; judge from the question alone)"
    s = {"benchmark": b, "what_the_solver_is_shown": shown, "task": r["task"],
         "question": (r.get("question") or "")[:6000], "expected_answer": (ans or "")[:1500]}
    if b == "BlueprintSymVL":
        s["symbol_to_find"] = r.get("asset", "")
    if opts:
        s["answer_options"] = opts
    return s


def build_pool() -> list[dict]:
    rows = []
    for name in TIERS:
        src = load(name, "count_find") if name == "BlueprintSymVL" else load(name)
        kept = [r for r in src if r.get("language", "en") == "en"]
        if name == "BlueprintSymVL":
            for r in kept:
                r.setdefault("meta", {})
        if not kept:
            raise SystemExit(f"zero questions kept for {name}")
        print(f"  {name:17} {len(src):5} read, {len(kept):5} kept (English)")
        for r in kept:
            st_ = state_for(r)
            a_ = r.get("answer")
            long_ = a_ if isinstance(a_, str) else json.dumps(a_, ensure_ascii=False)
            rows.append({"benchmark": name, "id": r["id"], "task": r["task"], "tier": TIERS[name],
                         "input": input_of(r), "answer_form": answer_form(r), "state": st_,
                         "answer_long": st_["expected_answer"] if a_ is None or long_ in ("None", "", "null")
                         else long_[:4000]})
    return rows


# ---------------------------------------------------------------- the questions Jev answers (see DIMENSIONS.md)
EVIDENCE = {
    "printed_text": "words or numbers written on the drawing or document as text: labels, tags, room names, notes, "
                    "title-block entries, dimension strings",
    "table": "a table or key: a schedule (door, window, panel, footing, equipment), a parts list, a legend laid out "
             "as a key, or a sheet index",
    "symbols": "drawn graphic symbols or objects that are not words and must be recognised by their shape: door "
               "swings, windows, fixtures, outlets, valves, footings drawn as shapes, north arrows",
    "geometry": "the drawn lines themselves: positions, lengths, distances, areas, angles, shapes or relative sizes "
                "that must be measured or judged from the drawing because the number is not written on it",
    "sheet_structure": "how the sheet or drawing set is organised: which views or details exist, grid lines, "
                       "callouts and their targets, sheet numbers, revision status, where blocks sit on the page",
    "other_sheets": "more than one sheet or page of a drawing set",
    "external_document": "a document that is not a drawing: a specification, a building code, a rules document, a "
                         "product submittal or a standard",
    "model_data": "the elements and properties stored in a BIM or IFC model",
    "outside_knowledge": "knowledge that is not in any input the solver is given: engineering, construction or design "
                         "knowledge, or a code requirement the solver must already know",
}
OPS = {
    "read": "find and copy a value that is stated in the input",
    "count": "count items",
    "enumerate": "list every item that meets a condition",
    "measure": "measure a length, area, distance, angle or position from the drawn geometry, using a scale or "
               "proportions",
    "arithmetic": "do arithmetic: add, subtract, multiply, divide, convert units or sum quantities",
    "compare": "compare or rank two or more things",
    "trace": "follow a connection or a reference: a route through rooms, a pipe or circuit, a callout to its detail, "
             "or one sheet to another",
    "rule_check": "check something against a rule, code, specification or requirement",
    "spatial_transform": "imagine the space from another view: turn a 2D drawing into 3D, a plan into a section, "
                         "rotate it, or match a drawing to a photo of the real space",
    "write": "produce something new: code, a model, an edit to a drawing, or a written explanation",
}
MAIN_OP = {
    "read_value": "Find and copy one value stated in the input.",
    "yes_no_check": "Decide yes/no or true/false about something stated or shown.",
    "count": "Count how many items there are.",
    "list_all": "List every item that meets a condition.",
    "measure": "Measure a length, area, distance, angle or position from the drawn geometry.",
    "calculate": "Calculate a number from values that were read (sum, product, unit conversion, formula).",
    "compare_or_choose": "Compare or rank things, or choose the option that fits best.",
    "trace_connection": "Follow a route, a circuit or pipe, a callout or a reference to reach the answer.",
    "check_against_rule": "Decide whether something meets a rule, code, specification or requirement.",
    "interpret_meaning": "Work out what something means or is for: a symbol, an abbreviation, a room's use.",
    "transform_view": "Match or convert between views: 2D and 3D, plan and section, drawing and photo.",
    "recall_knowledge": "Answer from knowledge the solver already has, not from a provided input.",
    "write_or_edit": "Produce code, a model, an edit to a drawing, or a written explanation.",
}
BREADTH = {
    "pointed": "The question names exactly where to look (a tag, a named room, a named schedule, a rule number, a "
               "marked point) and the answer is right there.",
    "one_view": "The solver must search across one whole plan, view or picture.",
    "whole_sheet": "The solver must look across a whole sheet with several views, blocks or tables.",
    "several_sheets_or_documents": "The solver must combine several sheets, pages or documents.",
    "whole_model": "The solver must search a whole BIM model or database.",
    "nothing_to_search": "The answer comes from knowledge or from the question text alone; there is nothing to "
                         "search.",
}
KNOWLEDGE = {
    "none": "Nothing beyond what is in the input and the question.",
    "everyday": "Only common sense or everyday knowledge.",
    "drafting_conventions": "How drawings are read: what symbols, abbreviations, line types, hatches, tags or scale "
                            "notation mean.",
    "technical": "Engineering, construction or design knowledge: how systems, materials, structures or spaces work.",
    "named_code_or_standard": "The content of a specific code, standard or rule set.",
}
SUBJECT = {
    "element_attribute": "The size, type, material, rating or specification of a named element.",
    "quantity": "How many or how much of something.",
    "location_layout": "Where something is, what is next to what, routes, or how spaces are arranged.",
    "dimension": "A length, distance, area, volume or angle.",
    "document_info": "Sheet number, title, scale, date, revision, project name, or who drew or approved it.",
    "scope_responsibility": "New versus existing, work by others, or what is in or out of the contract or package.",
    "requirement": "What a code, specification or rule requires, or whether it is met.",
    "system_connection": "How things are connected: circuits, piping, ducts, or references between drawings.",
    "design_judgement": "Which design option is better, or what a space or element is for.",
    "drawing_production": "Creating or editing drawings or building models.",
    "general_knowledge": "A fact or concept not tied to a specific drawing.",
}
DISCIPLINE = {
    "architectural": "Architecture: rooms, doors, windows, finishes, layouts.",
    "structural": "Structure: footings, beams, columns, slabs, reinforcement, steel.",
    "electrical": "Electrical: power, lighting, panels, circuits, outlets.",
    "mechanical_hvac": "Building mechanical: heating, ventilation, air conditioning, ducts.",
    "plumbing_fire": "Plumbing, drainage or fire protection.",
    "civil_site": "Civil and site works: grading, roads, utilities outside the building.",
    "mechanical_part_design": "Design of machine parts and assemblies (not buildings).",
    "vehicle_engineering": "Vehicle design and competition rules.",
    "building_energy": "Building energy performance and simulation.",
    "multi_or_general": "Several disciplines at once, or none in particular.",
}
CONTRACTOROS = {  # their definitions, word for word, from contractoros.build/benchmarks (2026-11-07)
    "reading_the_sheet": "Reading the sheet: finding a fact the drawing states outright, in the title block, the "
                         "general notes or the legend.",
    "schedules": "Schedules: pulling one value out of a table such as a door schedule, panel schedule or equipment "
                 "list.",
    "counting": "Counting: counting tagged items on a plan, like fittings or outlets.",
    "element_detail": "Element detail: the size, type or material of a named element, like a beam size, a pipe "
                      "material or a cable size.",
    "scale_and_measurement": "Scale and measurement: distances, areas and volumes the model has to measure off the "
                             "drawing at scale, because the number isn't printed anywhere.",
    "cross_referencing": "Cross-referencing: answers that need more than one sheet, or tracing a single line diagram "
                         "through.",
    "scope": "Scope: what's in and what's out: new or existing, who supplies it, and whether it's in this package or "
             "another one.",
    "sheet_structure": "Sheet structure: reading the sheet itself: how many details or grid lines it has, and what "
                       "revision it's at.",
    "knowing_when_to_stop": "Knowing when to stop: questions the drawings don't answer, where the right answer is to "
                            "say so.",
    "none_of_these": "None of these: the question is not about reading a construction drawing set in any of the ways "
                     "above (for example general knowledge, writing code, rule text, BIM model queries, photos).",
}


def questions():
    from typesafe_sdk import Choice, Noul, NoulCriteria, Score
    q = {}
    for k, d in EVIDENCE.items():
        q[f"ev_{k}"] = Noul(
            instructions=f"`what_the_solver_is_shown` describes the solver's inputs. To reach the correct answer "
                         f"(`expected_answer`) to `question`, must the solver get information from {d}?",
            criteria=NoulCriteria(true=f"Some information needed for the correct answer comes from {d}.",
                                  false=f"The correct answer can be reached without {d}."))
    for k, d in OPS.items():  # v2 (after pilot 1 over-fired): "necessary", not "at some step"
        q[f"op_{k}"] = Noul(
            instructions=f"Is it necessary to {d} in order to reach the correct answer (`expected_answer`) to "
                         f"`question`? Answer yes only if a careful solver cannot reach the correct answer without "
                         f"doing it.",
            criteria=NoulCriteria(true=f"The correct answer cannot be reached without having to {d}.",
                                  false=f"The correct answer can be reached without having to {d}; it is optional "
                                        f"or not involved."))
    q["main_op"] = Choice(
        instructions="Which operation finally produces the correct answer (`expected_answer`) to `question`?",
        criteria=MAIN_OP)
    q["breadth"] = Choice(
        instructions="Given `what_the_solver_is_shown`, how much of the input must the solver search to answer "
                     "`question` correctly?", criteria=BREADTH)
    q["item_load"] = Score(
        instructions="How many separate items (objects, values, rooms, rules, elements) must the solver find or "
                     "handle to answer `question` correctly (the correct answer is `expected_answer`)?",
        criteria=["One item or value.", "Two to five items.", "Six to twenty items.", "More than twenty items."])
    q["steps"] = Score(
        instructions="How many distinct steps does a careful solver need to go from the inputs to the correct "
                     "answer of `question`?",
        criteria=["One step: find or recall the answer and give it.", "Two steps.", "Three or four steps.",
                  "Five or more steps, or an open-ended procedure."])
    q["knowledge"] = Choice(
        instructions="What is the most demanding kind of knowledge, not contained in the inputs, that the solver "
                     "needs to answer `question` correctly?", criteria=KNOWLEDGE)
    q["answerable"] = Noul(  # v2 (after pilot 1): judged from what the expected answer says, not from the inputs
        instructions="Does `expected_answer` give a real answer to `question` (a value, a choice, a finding, code), "
                     "rather than saying that the information is missing, not provided, or cannot be determined?",
        criteria=NoulCriteria(true="`expected_answer` gives a real answer.",
                              false="`expected_answer` says the information is missing, not provided, incomplete, "
                                    "or cannot be determined from what was given."))
    q["subject"] = Choice(instructions="What is `question` about?", criteria=SUBJECT)
    q["discipline"] = Choice(instructions="Which discipline does `question` belong to?", criteria=DISCIPLINE)
    q["contractoros"] = Choice(
        instructions="A construction drawing benchmark sorts its questions into the categories below. Which one "
                     "fits `question` best?", criteria=CONTRACTOROS)
    return q


def qset_hash() -> str:
    blob = json.dumps([EVIDENCE, OPS, MAIN_OP, BREADTH, KNOWLEDGE, SUBJECT, DISCIPLINE, CONTRACTOROS],
                      sort_keys=True)
    return hashlib.sha256((blob + Path(__file__).read_text(encoding="utf-8").split("def questions")[1]
                           .split("def qset_hash")[0]).encode()).hexdigest()[:16]


def missing_question():
    """v3 of J8, asked alone after check 1 (DIMENSIONS.md section 8, 2026-11-07 after the full run)."""
    from typesafe_sdk import Noul, NoulCriteria
    return {"missing_flagged": Noul(
        instructions="Does `expected_answer` say that some information needed to answer or carry out `question` is "
                     "missing, not provided, ambiguous, or cannot be determined from what was given? This includes "
                     "an expected answer that flags or records missing information, and one that gives only an "
                     "estimate because the information is missing.",
        criteria=NoulCriteria(true="`expected_answer` flags that needed information is missing or cannot be "
                                   "determined.",
                              false="`expected_answer` answers or carries out `question` without flagging any "
                                    "missing information."))}


def done_keys(path: Path) -> set:
    if not path.exists():
        return set()
    return {(x["benchmark"], x["id"]) for x in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def spent() -> tuple[int, float]:
    t = 0
    for p in (OUT / "jev_raw.jsonl", OUT / "jev_reask.jsonl", OUT / "jev_missing_v3.jsonl"):
        if p.exists():
            t += sum(json.loads(x)["input_tokens"] or 0 for x in p.read_text(encoding="utf-8").splitlines())
    return t, t * PRICE_PER_TOKEN


async def ask(todo: list[dict], path: Path, qs=None, qh=None, long_answer=False) -> int:
    from typesafe_sdk import AsyncTypeSafeClient
    qs, qh = (qs, qh) if qs else (questions(), qset_hash())
    sem, lock, fails, tok = asyncio.Semaphore(8), asyncio.Lock(), [], [0]
    base_tokens, base_cost = spent()
    print(f"to ask: {len(todo)}; spent so far {base_tokens:,} tokens (${base_cost:.2f}); question set {qh}")
    stop = asyncio.Event()

    async with AsyncTypeSafeClient(model=MODEL) as client:
        async def one(r: dict) -> None:
            if stop.is_set():
                return
            async with sem:
                try:
                    state = {**r["state"], "expected_answer": r["answer_long"]} if long_answer else r["state"]
                    res = await client.system_one(state=state, questions=qs)
                except Exception as e:  # noqa: BLE001 - recorded, the run goes on
                    fails.append((r["benchmark"], r["id"], repr(e)[:300]))
                    return
            line = {"benchmark": r["benchmark"], "id": r["id"], "task": r["task"], "model": res.model, "qset": qh,
                    "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "input_tokens": res.usage.input_tokens,
                    "answers": {k: v.model_dump(mode="json") for k, v in res.answers.items()}}
            async with lock:
                tok[0] += res.usage.input_tokens or 0
                with path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(line, ensure_ascii=False) + "\n")
                if (base_tokens + tok[0]) * PRICE_PER_TOKEN > COST_CAP:
                    stop.set()

        await asyncio.gather(*(one(r) for r in todo))
    print(f"asked {len(todo) - len(fails)}, failed {len(fails)}, tokens this run {tok[0]:,} "
          f"(${tok[0] * PRICE_PER_TOKEN:.2f}); {'STOPPED AT COST CAP' if stop.is_set() else ''}")
    for f in fails[:10]:
        print("  FAIL", f)
    return 1 if fails or stop.is_set() else 0


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "pool":
        rows = build_pool()
        with (OUT / "pool.jsonl").open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{len(rows)} questions in the pool")
        return 0 if rows else 2
    pool = [json.loads(x) for x in (OUT / "pool.jsonl").read_text(encoding="utf-8").splitlines()]
    if not pool:
        print("empty pool")
        return 2
    if step == "jev":
        path = OUT / "jev_raw.jsonl"
        done = done_keys(path)
        todo = [r for r in pool if (r["benchmark"], r["id"]) not in done]
        if "--limit" in sys.argv:
            n = int(sys.argv[sys.argv.index("--limit") + 1])
            rng = random.Random(20261107)
            per = {}
            for r in todo:
                per.setdefault(r["benchmark"], []).append(r)
            todo = [x for rs in per.values() for x in rng.sample(rs, min(n, len(rs)))]
        return asyncio.run(ask(todo, path))
    if step == "reask":
        path = OUT / "jev_reask.jsonl"
        done = done_keys(OUT / "jev_raw.jsonl")
        rng = random.Random(7)
        sample = rng.sample([r for r in pool if (r["benchmark"], r["id"]) in done], 100)
        have = done_keys(path)
        return asyncio.run(ask([r for r in sample if (r["benchmark"], r["id"]) not in have], path))
    if step == "missing":
        path = OUT / "jev_missing_v3.jsonl"
        have = done_keys(path)
        q3 = missing_question()
        h3 = hashlib.sha256(json.dumps({k: v.model_dump(mode="json") for k, v in q3.items()},
                                       sort_keys=True).encode()).hexdigest()[:16]
        return asyncio.run(ask([r for r in pool if (r["benchmark"], r["id"]) not in have], path, q3, h3, True))
    if step == "cost":
        t, c = spent()
        print(f"{t:,} input tokens, about ${c:.2f}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
