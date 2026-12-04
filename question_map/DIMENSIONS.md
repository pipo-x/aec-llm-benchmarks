# Question map: dimensions, rules and checks (written 2026-11-07, BEFORE any tagging)

*Published copy: a person's name, private file paths and the pointer to a private notes file were edited out.
The definitions, rules, bars and dated changes are as written.*

**What this is for.** Every question in the benchmarks gets described by the same set of features ("dimensions").
Questions that look alike are then grouped, and each group gets the harness parts it needs plus the points lost there
today. **No model is evaluated.** Jev (TypeSafe, `jev-1.14.0`, text only) is used as a tagger, and its tags are
checked against independent sources (section 6).

This file was written before the first Jev call. Any change after tagging starts is added at the bottom with a date,
and the earlier text stays as it was.

## 1. Which questions

| tier | benchmark | questions | the solver is given |
|---|---|---:|---|
| core: construction drawings | AECV-Bench (AECFoundry) | 312 | one floor plan (counting), or one drawing sheet (QA) |
| core | AEC-Bench (Nomic) | 196 | a whole drawing set as a PDF, sometimes a spec or a submittal |
| core | DrawingVQA | 92 | one structural sheet (images not public; questions are) |
| core | ArchSIBench | 3,000 | plans, sections, diagrams; some photos/renders; some option pictures |
| core (scores only) | ContractorOS Drawing Q&A | 169, **not public** | 9 real drawing sets. Only the categories and per-model scores are published at <https://contractoros.build/benchmarks/> |
| related drawings, not buildings | MechVQA, English questions only | 335 of 1,185 | one mechanical part/assembly drawing |
| related | DesignQA | 1,451 | the Formula SAE rules document, sometimes with a CAD view or a part drawing |
| related | BlueprintSymVL | 200 | a crop of a synthetic P&ID with one example symbol |
| AEC, not a drawing | IFC-Bench | 1,026 | an IFC (BIM) model |
| AEC, not a drawing | DrafterBench | 1,920 | a text instruction; the solver writes code that edits a drawing PDF |
| AEC, not a drawing | CEQuest | 164 | text only |
| AEC, not a drawing | LLM-BEM-Engineer | 378 | text only; the solver writes a building energy model |

Left out:
- AECBench, which is Chinese (a scope choice: English questions only).
- MechVQA's 850 Chinese questions.
- PIDQA (32,000 templated process-plant questions) and Circuit-VQA (electronics): not construction.
- TakeoffBench, which is private.

Benchmarks found by the web search are added in section 8 if their questions and answer keys are public.

## 2. The dimensions

**A = facts** read from the benchmark by code; no judgment.
**J = judged by Jev** from the text: what the solver is shown, the task name, the question, the options and the expected answer. **No image is sent.**
**C = computed in code** from A and J.

The exact Jev wording is in `scripts/tag_jev.py`. The definitions below are the same, shortened.

### Facts (A)
- **A1 input**: one drawing image · drawing image + example symbol · photo/render or picture options · drawing-set PDF ·
  non-drawing document · IFC model · text only.
- **A2 answer form**: option letter · number · short text (< 60 characters) · long text · list · structured report ·
  code that edits a drawing · simulation model.
- **A3 language**: en (all kept questions).

### What makes it hard (J)
Each is a separate question, so several can be true at once.

**J1. Evidence: where the answer has to come from.** Nine yes/no questions:

| flag | yes means the solver must get information from... |
|---|---|
| `printed_text` | words or numbers written as text: labels, tags, room names, notes, title-block entries, dimension strings |
| `table` | a table or key: a schedule, parts list, legend laid out as a key, sheet index |
| `symbols` | drawn graphic symbols or objects that are not words: door swings, fixtures, outlets, valves, footings drawn as shapes |
| `geometry` | the drawn lines themselves: positions, lengths, distances, areas, angles or relative sizes that are NOT written as numbers |
| `sheet_structure` | how the sheet or set is organised: which views/details exist, grid lines, callouts and their targets, sheet numbers, revisions, where blocks sit |
| `other_sheets` | more than one sheet or page of a drawing set |
| `external_document` | a non-drawing document: specification, building code, rules document, submittal, standard |
| `model_data` | a BIM/IFC model's elements and properties |
| `outside_knowledge` | knowledge that is in none of the inputs: engineering, construction or design knowledge, or a code the solver must already know |

**J2. Operations: what must be done at some step.** Ten yes/no questions:

| flag | what it means |
|---|---|
| `read` | copy a stated value |
| `count` | |
| `enumerate` | list every item that meets a condition |
| `measure` | from geometry, at scale or by proportion |
| `arithmetic` | |
| `compare` | compare or rank |
| `trace` | follow a route, a pipe or circuit, a callout to its detail, or one sheet to another |
| `rule_check` | check against a rule, code or requirement |
| `spatial_transform` | 2D↔3D, plan↔section, rotation, drawing↔photo |
| `write` | produce code, a model, an edit or an explanation |

**J3. Main operation**: the one operation that finally produces the answer. A Choice of:
- read value
- yes/no check
- count
- list all
- measure
- calculate
- compare/choose
- trace connection
- check against rule
- interpret meaning
- transform view
- recall knowledge
- write/edit

**J4. Search breadth**: a Choice of:
- **pointed**: the question names where to look, and the answer is there
- **one view**: the whole of one plan, view or picture must be searched
- **whole sheet**: several views or blocks on one sheet
- **several sheets/documents**
- **whole model**: BIM or database
- **nothing to search**: knowledge only

**J5. Item load** (Score 0–3): how many separate items must be found or handled: 1 · 2–5 · 6–20 · more than 20.

**J6. Steps** (Score 0–3): 1 · 2 · 3–4 · 5 or more / open-ended procedure.

**J7. Outside knowledge**: the most demanding kind needed. A Choice of:
- none
- everyday
- drafting conventions: symbols, abbreviations, line types, scale notation, tags
- technical: engineering, construction or design
- a named code or standard

**J8. Answerable** (yes/no): do the inputs contain the answer, or allow it to be worked out? "No" means the correct
response is to say the information is missing. This matches ContractorOS's "knowing when to stop" and IFC-Bench's
"incomplete information".

**J9. Subject**: what the question is about. A Choice of:
- element attribute (size, type, material, rating)
- quantity
- location/layout
- dimension
- document info (sheet number, title, scale, date, revision)
- scope/responsibility (new vs existing, by others, in or out of the package)
- requirement (what a code or spec requires, or whether it is met)
- system connection
- design judgement
- drawing production
- general knowledge

**J10. Discipline**: a Choice of:
- architectural
- structural
- electrical
- mechanical/HVAC
- plumbing/fire
- civil/site
- mechanical part design
- vehicle engineering
- building energy
- multi/general

**J11. ContractorOS category** (the crosswalk): their 9 categories, with their own definitions word for word, plus
"none of these". This puts every public question in their language. Their scores can then sit beside ours.

### Why these and not just ContractorOS's nine
ContractorOS's categories mix three things:
- **where** the answer is: "Schedules" is a table, "Reading the sheet" is title block, notes and legend;
- **what is done**: "Counting", "Scale and measurement";
- **what it is about**: "Scope", "Element detail".

So one category can hide two different problems. For example, "Counting" covers both tags read as text and symbols
that must be recognised. Those need different harness parts: a text reader in the first case, a detector in the
second. The dimensions here keep the three apart: evidence (J1), operation (J2/J3) and subject (J9). They add what drives
difficulty and is missing from their categories:
- search breadth (J4);
- item load (J5);
- steps (J6);
- outside knowledge (J7).

J11 keeps the link to their categories. Section 5 shows the crosswalk. Each of their categories is checked against the
cell of this space it should fall in, and the spread is measured, not assumed.

## 3. Harness parts, derived in code (C)

A question needs a part when its rule fires. These rules are fixed here, before the tags exist.

| part | what it is | fires when |
|---|---|---|
| TXT text reader | OCR with positions | `printed_text` |
| TAB table reader | schedules and keys as rows and columns | `table` |
| DET symbol detector | finds and lists drawn symbols with positions (+ legend matching) | `symbols` |
| RULES counting/definition rules | what counts as one item; what a symbol or abbreviation means | `symbols` and main op is count or list all, or knowledge = drafting conventions |
| MEAS measurement | reads the scale; measures lengths, areas, distances | `measure`, or (`geometry` and subject = dimension) |
| LAYOUT spatial graph | rooms, adjacency, routes, relative position | `geometry` and (main op is compare or trace, or subject = location/layout) |
| ENUM exhaustive search | tile/zoom loop + checklist, so nothing is missed | main op is count or list all, and item load ≥ 6–20, and breadth ≥ one view |
| SET sheet navigator | sheet index + callout graph across a set | `other_sheets`, or breadth = several sheets/documents, or `trace` with `sheet_structure` |
| CALC calculator | code execution for arithmetic | `arithmetic`, or main op = calculate |
| BIM query | IFC model query layer | input = IFC model or `model_data` |
| DOCS retrieval | finds the clause in a spec, code or rules document | `external_document`, or knowledge = named code/standard |
| KNOW domain knowledge | the model's own knowledge; fine-tuning or a reference library | knowledge = technical, and no DOCS |
| VIEW3D 3D reasoning | turns plans into 3D/views; no proven tool | `spatial_transform` |
| ABSTAIN guard | says "not in the drawings" instead of guessing | answerable = no |
| EDIT tool | drawing/PDF edit API | answer form = code that edits a drawing |
| SIM simulation tool | energy-model builder/validator | answer form = simulation model |

A J flag counts as "yes" at probability > 0.5. Flags between 0.3 and 0.7 are reported as unsure and never hidden.

## 4. Grouping (clustering)

- **Features**:
  - the 9 evidence flags;
  - the main operation;
  - search breadth;
  - outside knowledge;
  - answerable;
  - input (A1);
  - item load, bucketed.
- **Distance**: Gower. Each of the 7 feature groups weighs the same; the evidence flags inside their group use Jaccard.
- **Method**: average-linkage hierarchical clustering on the distinct feature profiles. Each benchmark weighs the same
  in the size counts, so ArchSIBench's 3,000 templated questions don't drown AECV's 312. Raw counts are also shown.
- **Number of groups**: chosen by silhouette for k = 8–40. If two k values are close, the one whose groups read as
  distinct problems wins, and that choice is written down.
- **Stability**: 200 bootstrap resamples, stratified by benchmark. Adjusted Rand index between each resample's
  clustering and the full clustering is reported per group. A group with median Jaccard < 0.5 across resamples is
  flagged as unstable.
- **Naming**: each group is named from its dominant feature values, with 3 example questions shown.

**Points lost per group** = Σ over its questions of (100 − best published score for that question's task) / 100. This
is the same best-of ceiling as `../harness/`, from `families.csv`. It is reported both raw and per benchmark
(divided by the benchmark's size). It says where the points are, not which model loses them.

## 5. Crosswalk to ContractorOS (expected, to be tested)

| their category | expected cell in this space |
|---|---|
| Reading the sheet | `printed_text`, read value, pointed |
| Schedules | `table`, read value, pointed or whole sheet |
| Counting | count; `symbols` OR `printed_text` (tags), one view or whole sheet |
| Element detail | element attribute, read value; `printed_text`/`table` |
| Scale and measurement | `geometry` + `measure`; dimension |
| Cross-referencing | `other_sheets` or `trace`; several sheets |
| Scope | scope/responsibility |
| Sheet structure | `sheet_structure`; document info, or count of views/grids |
| Knowing when to stop | answerable = no |

Test: for public questions that Jev puts in each ContractorOS category, how often does this space put them in the
expected cell? Where a category spreads across several of the groups here, that category hides more than one problem.

## 6. Checks on the tags (decided now)

1. **Outside oracle: the benchmarks' own labels.** These task labels fix a tag in advance:

   | benchmark task label | expected tag |
   |---|---|
   | AECV counting | main op = count, `symbols` |
   | ArchSIBench Navigation/* | `trace` |
   | ArchSIBench Absolute_Distance | `measure` |
   | ArchSIBench Transformation/* | `spatial_transform` |
   | IFC-Bench incomplete information | answerable = no |
   | IFC-Bench (all) | `model_data` |
   | DesignQA rule extraction: retrieval | `external_document`, main op = read value |
   | DrafterBench (all) | main op = write/edit |
   | AEC-Bench cross-reference-* | `trace` or `other_sheets` |
   | MechVQA Geometric Calculation | `arithmetic` or `measure` |
   | BlueprintSymVL | main op = count, `symbols` |
   | CEQuest | nothing to search |

   Agreement is reported per rule. Bar: ≥ 85% on each rule. A rule below the bar means that dimension's wording is
   revised and re-asked, and the miss is reported.
2. **Second tagger, blind**: a separate LLM agent tags 300 questions, stratified by benchmark (at least 15 each),
   from the definitions above, without seeing Jev's answers. Kappa per dimension is reported. Bar: κ ≥ 0.6 on the main
   operation and breadth, ≥ 0.5 on each evidence flag. This is a second machine opinion, not a human check, and is
   reported as such.
3. **Same answer twice**: 100 questions are re-asked and the share that keeps the same tag is reported.
4. Every count of questions selected by a filter is printed; a filter that selects zero stops the run.

**Cost cap**: Jev bills about $0.042 per million input tokens. The full run is expected under $2. The run stops itself
past $5.

## 7. Dimensions left out on purpose (what this cannot see)
- **What the pictures look like**: density, symbol size, resolution, drawing style. Jev sees only text, so two
  questions with the same wording on a clean and on a cluttered sheet get the same tags. AECV's image sizes are
  known (`../hypotheses/`), the others are not.
- **How each benchmark grades**: exact match, tolerance or judge. Not tagged here, because it differs inside a
  benchmark and has not been checked per task.
- **Whether the published answer key is right.** `../hypotheses/pilot/key_audit.csv` shows that some aren't.
- **ContractorOS's questions**: not public, so they are never tagged. Only their categories are mapped.

## 8. Changes after tagging started

**2026-11-07, after pilot 1.** Pilot 1 tagged 5 random questions per benchmark (55). Its answers are kept in
`data/jev_pilot_v1.jsonl`. These changes were made **before the full run**:

1. **The J2 operation flags were reworded.** The old wording was "must the solver, at some step, X?". The new wording
   is "is it necessary to X; yes only if a careful solver cannot reach the answer without it". In pilot 1, `compare`
   fired on 30 of 55 questions and `enumerate` on 17, including plain lookups. With the new wording on the same 55:
   `compare` 30 → 11, `enumerate` 17 → 9, `count` 24 → 18. The main operation (J3) was identical on all 55 both times.
2. **J8 (answerable) was reworded** so it is judged from what the expected answer says: "does `expected_answer` give a
   real answer, rather than saying the information is missing". The old wording ("do the inputs contain the answer")
   put knowledge-only questions (CEQuest) and questions with no key below 0.5.
3. **LLM-BEM-Engineer has no answer key** (all 378 answers are empty). Its state now says so. J8 is reported as "n/a"
   for it.
4. **New outside-oracle rule for J8.** DrafterBench labels each instruction `Complete` or `Error` (960 each).
   `Error` instructions leave out information, and their expected answer records it as missing ("missing" appears in
   910 of 960, against 50 of 960 `Complete`). Rule: `Error` → answerable = no, `Complete` → yes.
   The IFC-Bench "incomplete information" rule stays. Pilot 2 shows its expected answers often still give an
   estimate ("not explicitly defined... it can be implied that 6 units are present"), and Jev put those near 0.5. That
   rule is therefore expected to land below the 85% bar. This was noted before the full run, and the result will be
   reported as it comes.

**2026-11-07, after the full run (9,198 questions, $2.11), check 1 results and what was done about each rule below
the 85% bar.** Written before the fixes below were run.

- **J8 answerable failed on DrafterBench `Error` (439 of 960 = 45.7%) and IFC "incomplete information" (62.4%,
  expected).** Cause: the wording counts "code" as a real answer. DrafterBench's `Error` answers are code that does
  the operations it can and records the missing piece. 896 of those 960 carry the word "missing" inside the 1,500
  characters Jev saw; 64 carry it later. **Fix, as section 6 requires**: J8 is re-asked for all 9,198 as one new
  yes/no question, `missing_flagged`. It asks whether the expected answer flags, records or estimates around
  missing information. The expected answer is passed up to 4,000 characters. The old J8 answers stay in
  `jev_raw.jsonl`; the new ones go to `jev_missing_v3.jsonl`. From here on, answerable = not `missing_flagged`.
- **ArchSIBench Transformation → `spatial_transform` (77.8%)** is **not re-asked**.
  - 4 of its 5 tasks are at 100% (Different_Angle, Different_Dimensional, Drawing_to_Real_Scene, Same_Dimensional).
  - The 5th, Spatial_Semantics_to_Real_Scene, is at 6 of 150. It asks which photo matches a text description, which
    is not turning one view into another.
  - So the rule was broader than the dimension; the wording is not at fault. This departs from section 6, and is
    reported.
- **MechVQA Geometric Calculation → `arithmetic` or `measure` (71.9%, 41 of 57)** is **not re-asked**. Reading all
  16 misses: about 12 read a dimension printed on the drawing ("what is the labeled rib width"; "can be directly read
  ... as 4 mm"), so the benchmark's task label is broader than its questions. About 4 are real misses (bolt circle
  and pitch circle diameters, a hole spacing). Reported as it stands.

**2026-11-07, grouping: what the registered method gave, and one extra grouping (post hoc).**
- The registered method (section 4) picks k = 8 (silhouette 0.293; k = 9 is within 0.01). Those 8 groups mostly
  re-create the benchmarks: all of IFC-Bench in one group, all of ArchSIBench in another, DesignQA and DrafterBench
  each alone. The reason is that the input (A1) and the benchmark almost determine each other. This is reported as
  the registered result.
- **Added after seeing it** (so exploratory, and labelled that way wherever it is used): a second grouping of only
  the questions that read drawings, using only the problem features. These are the 9 evidence flags, main operation,
  breadth, outside knowledge, answerable and item load; input is dropped.
  - "Questions that read drawings" means input = one drawing image, drawing set (PDF), or picture, plus DesignQA's
    drawing-image questions.
  - k is chosen by silhouette in 12–40, and the same bootstrap stability is reported.
  - This grouping is the one used to cut across benchmarks. The question it answers is which problems recur in
    several benchmarks.

**2026-11-07, after both groupings ran: problem types (post hoc, a rule, not a clustering).**
- **Registered grouping**: k = 8, silhouette 0.315. It re-creates the benchmarks.
- **Post-hoc drawing grouping**: k = 28, silhouette 0.295 (k = 27–31 within 0.01).
  - One group holds 1,741 questions. It mixes counting symbols (BlueprintSymVL, AECV) with comparing room sizes and
    distances (ArchSIBench), because breadth and knowledge dominate the distance.
  - Many other groups hold 3–30 questions.
  - Silhouettes of about 0.3 mean weak natural structure. The questions do not fall into clean natural clusters
    beyond the benchmarks' own templates.
- Check 2 also showed that `knowledge` is the least reliable choice (blind κ 0.42), while main operation (κ 0.78),
  `symbols` and `geometry` (κ 0.69) hold up.
- So the map the report leads with is a fixed rule over the dimensions that held up. It assigns each question one
  **problem type**, using main operation first and then evidence (`analyse.py`, `problem_type()`). Each type gets:
  - its harness parts (section 3 rules, aggregated);
  - its benchmarks;
  - its ContractorOS categories;
  - its best published score and points lost.
- Both clusterings stay in `results/` and in the report as the evidence for why a rule was used.
