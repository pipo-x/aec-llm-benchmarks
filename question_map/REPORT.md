# What the benchmark questions need, and which harness parts would raise the scores

2026-11-07.
- **Inputs**: 9,198 public questions from 13 benchmarks (AECBench, which is Chinese, and MechVQA's Chinese questions
  are left out), plus ContractorOS's published results (<https://contractoros.build/benchmarks/>, read 2026-11-07).
- **Method**: fixed in `DIMENSIONS.md` before tagging, with every later change dated at its bottom.
- **Tagging**: Jev (TypeSafe, `jev-1.14.0`, text only), **$2.40** in total. Jev's answers are published as tags
  keyed by question id: `data/tags_raw.jsonl.gz` and `data/jev_missing_v3.jsonl.gz`.

No model was evaluated.

## In plain English

1. **The questions sort into 18 problem types, and only a few hold most of the lost points.** Ranked by points lost,
   the top four are:
   - **counting drawn symbols**;
   - **querying a BIM model**;
   - **checking against a code or spec**;
   - **measuring off the drawing**.

   Reading printed text, tables and sheet references is mostly solved (83–87% best-of).
2. **Counting drawn symbols is the biggest single loss.** It covers 409 questions in 6 benchmarks, with a best
   published score of **54%**.
   - ContractorOS: the same model gains **+26 points** on counting inside a harness.
   - CLE (Togal's benchmark): Togal's own purpose-built tool scores **97** (out of 100) at locating symbols, where
     the best general model scores **32**.
   - A frozen door/window detector of mine **lost** on AECV (9% vs 32% exact, `../harness/`). The route looks
     right, but the tool needs the fixes listed there: merge, counting rules, and training data in the target style.
3. **Measurement is badly under-tested in the public benchmarks.** 93% of public "measure" questions are multiple
   choice ("which room is larger"), so they look easy (74%). Where a number must be produced, models fail:
   - ContractorOS measurement: **18%** alone, **64%** in a harness;
   - ContractorOS takeoff measured lines: **4–8%** right;
   - CLE area and wall tracing: **20–24%** for general models against **94–97%** for Togal's tool.

   Measurement is the second harness part to build. It is the biggest real-world gap, even though the public
   benchmarks barely show it.
4. **BIM (IFC) questions are their own world.** 1,026 questions, best published score 56%. They need a model-query
   layer, not vision.
5. **Checking drawings against codes and specs is weak (56%).** It needs:
   - document retrieval;
   - sheet navigation;
   - a calculator.

   AEC-Bench's submittal review sits at 23%.
6. **A harness must keep a "the drawings don't show this" rule.** Harnesses made models worse at stopping on
   ContractorOS: 12 of 17 pairs lost on it. About 1,460 public questions expect the answer to flag missing
   information, mostly DrafterBench and IFC-Bench.
7. **The automatic clustering mostly re-created the benchmarks themselves.** It was the method set before tagging,
   and it found weak natural structure (silhouette about 0.3). So the map this report leads with is a fixed rule
   over the two most reliable dimensions: what you do, and where the answer comes from. That rule is written down
   and checked.

## 1. The dimensions (full definitions in `DIMENSIONS.md`)

Each question gets:
- **Facts** read from the benchmark:
  - **input**: one drawing, a drawing set, a picture, an IFC model, a document, or text;
  - **answer form**: option, number, text, code, ….
- **Eleven judged dimensions**:
  - **evidence**: 9 yes/no flags. The answer must come from printed text, a table, drawn symbols, drawn geometry,
    sheet structure, other sheets, a non-drawing document, BIM data, or outside knowledge.
  - **operations**: 10 yes/no flags.
  - **main operation**
  - **search breadth**: pointed, one view, whole sheet, several sheets, whole model, or nothing to search.
  - **item load**: 1, 2–5, 6–20, or more than 20.
  - **steps**
  - **outside knowledge**
  - **missing information**: does the right answer flag that something is missing?
  - **subject**
  - **discipline**
  - **ContractorOS category**: their definitions word for word, as a crosswalk.
- **Harness parts**, derived by fixed rules (`DIMENSIONS.md` section 3):

  | part | what it is |
  |---|---|
  | TXT | text reader |
  | TAB | table reader |
  | DET | symbol detector |
  | RULES | counting and definition rules |
  | MEAS | measurement |
  | LAYOUT | spatial graph |
  | ENUM | exhaustive search |
  | SET | sheet navigator |
  | CALC | calculator |
  | BIM | IFC query layer |
  | DOCS | document retrieval |
  | KNOW | domain knowledge |
  | VIEW3D | 3D reasoning |
  | ABSTAIN | "not in the drawings" guard |
  | EDIT | drawing edit tool |
  | SIM | simulation tool |

## 2. Can the tags be trusted?

| check | result |
|---|---|
| **Benchmarks' own labels** (17 rules set beforehand; bar 85%) | 13 pass, most at 99–100%. Four fall below the bar: |
| | • **ArchSIBench "Transformation" → view transform, 78%.** 4 of 5 tasks score 100%. The fifth matches a text description to a photo, which isn't a view transform. |
| | • **MechVQA "Geometric Calculation" → arithmetic, 72%.** Reading all 16 misses, about 12 are plain lookups of a printed dimension, so the benchmark's label is loose. |
| | • **The missing-information question**, which needed a re-ask. After the re-ask, DrafterBench `Error` → flagged is 96%, IFC "incomplete information" 76%, and DrafterBench `Complete` → not flagged 71%. |
| **Blind second tagger**: a separate LLM agent, *not a human*, 300 questions | Agreement (κ, kappa, measures agreement beyond chance; 1 is perfect): main operation **0.78**, breadth **0.71**, subject 0.88, discipline 0.91, ContractorOS category 0.72.<br>Evidence flags:<br>• `symbols` 0.69<br>• `geometry` 0.69<br>• `external_document` 0.83<br>• `model_data` 1.0<br>• `printed_text` 0.42<br>• `table` 0.49<br>• `sheet_structure` 0.39<br>• `other_sheets` 0.47<br>The last four are below the 0.5 bar; on them Jev says "yes" more often than the second tagger does.<br>Outside knowledge: **0.42**, the least reliable. |
| **Same question asked twice** (100) | Main operation the same 99%, ContractorOS category 100%, breadth 96%. Yes/no flags flip 0.8 times per 100. |

What follows from this:
- The parts that rest on reliable tags can be trusted: **symbol detector, measurement, layout, BIM, documents**.
- The text reader, table reader and sheet navigator are **counted generously**: their reach is an upper bound.
- RULES is inflated too, because it partly rests on the "drafting conventions" knowledge tag (κ 0.42).

## 3. The map: problem types, the parts they need, and the points lost

- **Best now** is the best published model on that question's task family, a best-of ceiling. Togal's own tool is
  kept out of it.
- **Benchmark points lost** adds up, over benchmarks, how many points of each benchmark's score that type costs today.
  The types are sorted by it.
- Scores were not read for DesignQA, DrafterBench and LLM-BEM: those three have no points-lost figure.

| problem type | questions (benchmarks) | harness parts it needs | best now | points lost | outside evidence |
|---|---|---|---:|---:|---|
| **Count or list drawn symbols** | 409 (6: BlueprintSymVL, AECV, MechVQA, CLE, …) | DET + RULES (+ ENUM) | **54** | **99.7** | ContractorOS counting 32 → 76 in a harness; CLE: Togal tool 97 vs best general model 32 |
| **Query a BIM model** | 1,026 (IFC-Bench) | BIM + CALC (+ ENUM, ABSTAIN) | **56** | 44.0 | none outside |
| Read printed text on the sheet | 288 (7) | TXT | 87 | 25.7 | ContractorOS reading 86 → 97 |
| Recall domain knowledge | 168 (CEQuest) | KNOW | 75 | 25.2 | |
| Read a value from a table or schedule | 121 (6) | TXT + TAB | 83 | 20.1 | ContractorOS schedules 77 → 100 |
| **Check against a code, spec or rule** | 216 (5: AEC-Bench, DesignQA, RedlineBench, …) | TXT + DOCS + SET + CALC | **57** | 19.5 | AEC-Bench submittal review 23 |
| Trace a route or connection on one drawing | 355 (6) | DET + LAYOUT | 77 | 15.6 | |
| Judge layout and spatial relations | 1,215 (6, mostly ArchSIBench) | LAYOUT + DET | 77 | 12.7 | 92% multiple choice |
| Count or list printed items or rows | 61 (6) | TXT (+ TAB, SET) | 78 | 12.7 | |
| **Measure or compare sizes and distances** | 798 (5, mostly ArchSIBench) | MEAS + LAYOUT + DET | 74* | 11.5 | ContractorOS measurement **18** → 64 in a harness; takeoff measured lines 4–8%; CLE area/walls: general 20–24 vs Togal 94–97 |
| Match or transform views (2D-3D, drawing-photo) | 798 (7, mostly ArchSIBench) | VIEW3D + DET + LAYOUT | 82 | 10.8 | no tool shown to help |
| Trace references across sheets | 87 (AEC-Bench, DrawingVQA, RedlineBench) | SET + TAB + TXT | 85 | 8.4 | ContractorOS cross-referencing 62 → 85 |
| Write a review or report on a set | 24 | TXT + KNOW | 76 | 4.8 | |
| Interpret notation, symbols or purpose | 38 | TXT + RULES + DET | 79 | 4.3 | |
| Calculate from values read off the sheet | 43 | TXT + CALC | 83 | 3.3 | |
| Edit a drawing by writing code | 1,920 (DrafterBench) | EDIT (+ ABSTAIN) | n/a | n/a | a different job (code generation) |
| Look up text in a rules document | 1,253 (DesignQA) | TXT + DOCS | n/a | n/a | |
| Write an energy simulation model | 378 (LLM-BEM) | SIM | n/a | n/a | no answer key |

*93% of these are multiple choice. Where a number must be produced, scores are far lower; see "outside evidence".

Full numbers are in `results/problem_types.json`, with per-benchmark bests. Every question's tags, parts and type
are in `results/per_question.jsonl.gz`.

## 4. How to score better: the harness parts, ranked

The ranking weighs three things: points lost in the public benchmarks, how often the problem recurs across
benchmarks, and whether outside evidence shows the part actually closes the gap.

1. **Symbol detector + counting rules + exhaustive search (DET, RULES, ENUM).**
   - It is the biggest loss in the public questions (100 benchmark-points) and spans 6 benchmarks.
   - Outside evidence is strong: ContractorOS +26 in harnesses, and Togal's tool at 97 vs 32.
   - **The one proof run here says the tool must be built properly.** The frozen detector lost on AECV (`../harness/`).
     The next step is the fix list from that proof, then a fresh registered test.
2. **Measurement: scale reading plus geometry (MEAS), on top of the detector and layout.**
   - Small in public points (11.5), because public "measure" questions are multiple choice.
   - The largest real-world gap: ContractorOS 18% alone and 64% in a harness (+27, all 17 pairs gain), takeoff
     measured lines 4–8%, and CLE area/wall tracing 20–24% against 94–97% for a purpose-built tool.
   - **Benchmark-wise this is under-measured.** A harness that does it would show on ContractorOS, CLE and takeoff,
     not on ArchSIBench.
3. **BIM query layer (BIM + CALC).** One benchmark, but a large loss (44 points at 56%). The earlier plan stands:
   flatten IFC materials and properties, check how many keys a flat query answers, no LLM needed.
4. **Code/spec checking: document retrieval + sheet navigator + calculator (DOCS, SET, CALC).** At 57%, across
   AEC-Bench, DesignQA and RedlineBench. The weakest spot is review against a spec (submittal review 23%).
5. **The "not in the drawings" guard (ABSTAIN).** Cheap to add, and it guards against what harnesses broke on
   ContractorOS. It applies to 1,462 public questions, mostly DrafterBench and IFC.
6. **Not worth building first:**
   - text and table readers: already 83–87% best-of; ContractorOS reading and schedules are 86–100% in a harness;
   - 3D/view reasoning: no tool has been shown to help;
   - fine-tuning: see `../harness/`; for drawings a detector beats it.

## 5. What the automatic clustering showed (and why the map uses a rule)

| clustering | features | result |
|---|---|---|
| **Registered** (set before tagging) | all dimensions, including input | **k = 8**, silhouette 0.315. Stable (bootstrap Jaccard 0.95–1.0), but it **re-creates the benchmarks**: one group for IFC-Bench, one for ArchSIBench, one for DesignQA, and DrafterBench with LLM-BEM. Input and benchmark nearly determine each other. |
| **Drawing-only, post hoc** | 4,488 drawing-reading questions, problem features only | **k = 28**, silhouette 0.295, median stability 0.83. One group of 1,741 mixes counting symbols with comparing room sizes; many groups hold 3–30 questions. |

- A silhouette of about 0.3 means weak natural structure. The questions lie on a continuum, shaped by each
  benchmark's templates.
- The rule-based problem types agree only loosely with the drawing clustering (adjusted Rand index 0.15).
- `analyse.py` writes both clusterings to `results/groups_registered.json` and `results/groups_drawing.json`. They
  carry example questions, so they are not published; the group tables without examples are in `results/tables.txt`.

## 6. Per benchmark: where its lost points go (best-of ceiling)

| benchmark | points lost of 100 | which parts those points need (share of the lost points) |
|---|---:|---|
| BlueprintSymVL | 49.5 | DET 100% |
| CLE | 48.8 | RULES 98%, MEAS 86%, DET 82%, LAYOUT 65%, ENUM 57% |
| IFC-Bench | 44.0 | BIM 100%, CALC 60%, ENUM 40%, ABSTAIN 20% |
| DrawingVQA | 35.2 | TXT 95%, DET 49%, TAB 36%, SET 27% |
| RedlineBench | 29.4 | TXT 100%, SET 90%, TAB 65%, DET 46% |
| AEC-Bench | 28.1 | TXT 100%, SET 93%, DOCS 59%, TAB 46% |
| AECV-Bench | 24.7 | DET 87%, ENUM 65%, TXT 29% |
| CEQuest | 24.6 | KNOW 59% |
| ArchSIBench | 22.1 | DET 89%, LAYOUT 85%, MEAS 31% |
| MechVQA (English) | 18.1 | TXT 87%, DET 56%, TAB 24% |

A question can need several parts, so the shares add up to more than 100%.

## 7. Limits

- **Jev read text only.** How dense or cluttered a drawing is never entered the tags.
- **The ranking is not derived from the four weakest flags** (κ 0.39–0.49: text, table, sheet structure, other
  sheets) or from the knowledge tag (κ 0.42).
- **"Best now" is a best-of ceiling.** It mixes models per family, so a single model loses more. It also inherits key
  errors (`../hypotheses/pilot/key_audit.csv`).
- **Scores came from different places:**
  - **CLE**: per-family mean reward of the best general model (Togal's tool reported separately);
  - **RedlineBench**: per-issue mean of its best model, Claude Opus 5.5;
  - **AECV QA**: per question, Gemini 3.1 Pro;
  - **DrawingVQA**: the paper's Gemini-2.5-pro column.
- **ContractorOS questions were never seen.** The crosswalk translates their definitions.
- **Steps that departed from the plan** are all dated in `DIMENSIONS.md` section 8:
  - the problem types;
  - the drawing-only clustering;
  - the re-asked missing-information question;
  - the two oracle rules not re-asked.

## 8. Files

| file | what it holds |
|---|---|
| `DIMENSIONS.md` | the method, written before tagging, with every later change dated |
| `data/tags_raw.jsonl.gz` | **published.** Jev's answers flattened to one row per question: every probability, keyed by benchmark + id. No question text |
| `data/jev_missing_v3.jsonl.gz` | **published.** The re-asked missing-information question |
| `data/tags_reask.jsonl` | **published.** The 100 questions asked twice |
| `data/blind_tags_{1,2}.jsonl` | **published.** The blind second tagger |
| `results/per_question.jsonl.gz` | **published.** Every question's tags, harness parts, problem type and best published score |
| `results/` | **published**: `checks.json`, `problem_types.json`, `capabilities.json`, `crosswalk.json`, `tables.txt`. Example questions are removed from them |
| `contractoros/analysis.json` | **published.** Medians and harness gains computed from the ContractorOS score pages |
| `data/pool.jsonl` | not published (question text). Rebuilt by `tag_jev.py pool`: the 9,198 questions and the exact text Jev saw |
| `data/jev_raw.jsonl` | not published. Jev's raw answers; `flatten.py` turns them into `tags_raw.jsonl` |
| `data/question_scores.jsonl` | not published. Rebuilt by `score_map.py`: best published score per question |
| `data/scores_CLE.csv`, `data/scores_RedlineBench.csv` | not published. Rebuilt by `convert_new.py`: per-item model scores for the two added benchmarks |
| `results/groups_*.json` | not published (they carry example questions). Rebuilt by `analyse.py` |
| `../questions/CLE.jsonl`, `../questions/RedlineBench.jsonl` | not published. Rebuilt by `convert_new.py`: the two added benchmarks in the common layout |

Rerun, from the repo root, after `python scripts/fetch.py benchmarks BlueprintSymVL aecv-results extras` and the
two converters in `scripts/`:
- Convert the two added benchmarks: `python question_map/scripts/convert_new.py`
- Build the pool (code only): `python question_map/scripts/tag_jev.py pool`
- Tag again, only if wanted (the published tags make this optional; it needs the TypeSafe SDK and the
  `TYPESAFE_API_KEY` environment variable): `python question_map/scripts/tag_jev.py jev|reask|missing|cost`,
  then `python question_map/scripts/flatten.py`
- Scores: `python question_map/scripts/score_map.py`
- ContractorOS: `python question_map/scripts/parse_contractoros.py`, then
  `python question_map/scripts/contractoros_analysis.py`
- Analyse: `python question_map/scripts/analyse.py` (reads the `.gz` tag files directly)
