# Which add-on raises the benchmark scores most, and how to prove it before building

2026-11-07. Inputs:
- `families.csv`: 102 task families, 17,645 questions, 13 benchmark sets;
- `size_components.py` → `sizing_tables.txt` / `sizing.json`;
- the evidence behind it: `../hypotheses/SUMMARY.md` and `../hypotheses/pilot/LIT_RESULTS.md`.

No model was run for this.

## Proof 1 result (2026-11-07): the detector, as it stands, did NOT win

A frozen door/window detector was run on the 85 AECV-Bench floor plans it never trained on. The detector is a
small YOLO point detector trained on CubiCasa5K and FloorPlanCAD, from an unpublished experiment of mine; it scores
F1 0.90 on its own practice set. Its weights and tiling code are not in this repo.
- 20 plans were used only to pick the image scale;
- 65 plans were scored once.

The procedure was written down before the run. The aggregate result is in `proofs/aecv_detector_result.json`, and
`proofs/aecv_counts_score.py` is the scoring code. One run, one detector, 65 plans.

| on 65 unseen AECV plans (doors + windows, combined) | exact count | within ±1 | typical error |
|---|---:|---:|---:|
| the detector | **9%** | 25% | 4 (over-counts by ~4.5) |
| best AI model (`gemini_35_flash`, picked after the fact) | **32%** | 65% | 1 |
| median of 28 AI models | 11% | 25% | 30% MAPE |

**What went wrong.** From looking at the marks and a small check on the calibration plans after the scored run
(exploratory, not a second test):
- **Fragments.** The detector splits one window into two marks (one at each end) and leaves near-duplicate marks.
  Merging marks that sit close together on the 20 calibration plans cut the over-count from +3.9 to +0.8 per plan and
  raised exact counts from 5% to 20%.
- **AECV's counting rules.** They group adjacent windows and count each door leaf. The detector knows neither.
- **Other drawing styles and scales.** AECV's plans come in styles and sizes it never saw in training.

**What it changes.** The +9 to +19 points projected below for AECV counting assumed the detector works as well on
new drawings as it does on its own kind. It doesn't, yet. The detector stays the route with the most upside, but
only with three additions:
1. a size-aware merge;
2. a rules layer for counting conventions;
3. training data in the target drawings' style.

Each then needs a fresh test on plans not used here. Those 65 plans are now spent for this detector.

## The answer in one paragraph (written before proof 1; see above for what it changed)

**Build a symbol detector first.** It takes the drawing, lists every door, window or fixture with its position, and
the count is computed from that list.
- It is the biggest single gain on every drawing-counting benchmark:
  - BlueprintSymVL: +20 to +40 points;
  - AECV counting: +9 to +19;
  - DrawingVQA: +6 to +11.
- The evidence is strong, and some of it is my own: in an unpublished experiment a small YOLO detector found
  doors and windows far better than a fine-tuned vision-language model.

**Second, store what the detector finds, plus the rooms, in a room graph:** rooms, doors, which room touches which.
That is the "graph database" idea. It helps the layout questions:
- how many spaces;
- which room connects to which;
- how many rooms along a path.

The graph on its own fixes nothing. Its value comes from the detector and room extraction that fill it.

**Third, add a measurement tool** (scale, dimension strings, lengths and areas) for the distance and quantity questions.

**Fine-tuning comes last for drawings.** It wins on the mechanical benchmark, but for finding symbols a detector
beats it by a wide margin.

## How the questions split (what the answer lives in)

| the answer lives in | questions | typical bottleneck | add-on that targets it |
|---|---:|---|---|
| domain knowledge (codes, practice) | 7,042 | not retrieved, or not applied | code retrieval (weak evidence) |
| printed text | 4,496 | already read well (best model 98% on AECV text lookups) | text reader: little headroom left |
| layout / geometry | 3,681 | distances, adjacency, routes, sizes without printed numbers | room graph + measurement tool |
| an IFC/BIM model | 1,026 | nested properties, "list every" | BIM query layer |
| drawn symbols | 645 | finding and counting them | **symbol detector** |
| tables | 588 | rows and columns read wrongly | table reader |

Most questions sit in the two cheapest groups: text, and knowledge that a text model handles. The *failures*
concentrate in symbols, layout, tables and measurement. That is why the detector ranks first even though only 645
questions need it.

## Each add-on, sized

**Reach** is the number of questions whose bottleneck the add-on targets. **Failures** is how many of those the best
published model still gets wrong. **Points** is what the benchmark score would gain, as a low–high range.

Evidence grades:
- **A**: shown in an AEC benchmark or in my own experiment;
- **B**: shown in a related setting;
- **C**: plausible but not shown.

| add-on | evidence | reach | failures | biggest benchmark gains (points) |
|---|:-:|---:|---:|---|
| **Symbol detector (DET)** | A | 546 | 276 | BlueprintSymVL +20–40, AECV counting +9–19, DrawingVQA +6–11, AECV QA +2–4 |
| **Room graph (ROOM)** | B | 954 | 264 | AECV counting +4–10 (spaces), ArchSIBench +2–4, AECV QA +1–3 |
| **Measurement tool (MEAS)** | B | 1,841 | 445 | ArchSIBench +4–8, DrawingVQA +3–6, MechVQA +1–3 |
| **Table reader (TAB)** | A | 550 | 248 | DrawingVQA +2–4, AECBench +2–3, AECV QA +0.5–1 |
| BIM query layer (BIM) | C | 832 | 370 | IFC-Bench +7–18 |
| Code retrieval (CODE) | C | 6,492 | 993 | CEQuest +4–10, AECBench +2–5 |
| Sheet/reference graph (SET) | A | 106 | 17 | AEC-Bench +2–5 |
| Precision guard (GUARD) | C | 230 | 110 | AEC-Bench +1–4 (submittal review over-generates) |
| Definition resolver (DEF) | B | 240 | 27 | AECV counting +1–4 (labels in Finnish, counting rules) |
| Fine-tuning (FT) | B | 1,039 | 252 | MechVQA +2–5 (not AEC); little elsewhere |
| Text reader (TXT) | A | 177 | 31 | ≤ 2 anywhere: text is already read well |
| Sheet-region detector (REG) | B | 14 | 3 | AECV QA +0.5–1 |
| Crop/zoom search (ZOOM) | B | 102 | 2 | < 1 |

Per benchmark: the best-of score now (the best published model on each family) → with every add-on stacked (low – high):

| benchmark | now | stacked | what carries it |
|---|---:|---|---|
| BlueprintSymVL | 50.5 | 73–93 | DET |
| IFC-Bench | 56.0 | 69–84 | BIM |
| AECV counting | 57.3 | 81–98 | DET, ROOM, DEF |
| DrawingVQA | 64.8 | 79–93 | DET, MEAS, TAB |
| AEC-Bench | 71.9 | 80–90 | SET, GUARD, DET |
| CEQuest | 75.4 | 83–93 | CODE |
| ArchSIBench | 77.9 | 86–93 | MEAS, ROOM |
| AECBench | 80.1 | 85–91 | CODE, TAB |
| MechVQA (not AEC) | 81.8 | 88–95 | FT, MEAS |
| AECV QA | 86.5 | 92–97 | DET, ROOM |

**Not addressable by any of these:**
- DrafterBench (1,920): writing PDF-edit code is a different problem.
- LLM-BEM (378): has no answer key.
- ArchSIBench's photo and 3D-render tasks.
- DesignQA (1,451) and Circuit-VQA: no published scores read, so they count toward reach only.

## Three candidate add-ons, directly

- **Graph database?** Yes, but as the container, not the fix.
  - PIDQA is the proof. A detector plus a graph plus a database query counts P&ID symbols at 0.995.
  - The same graph queried *without* telling the LLM the schema scores 0.127.
  - So the gain comes from (1) what fills the graph (a detector, room extraction, sheet references) and (2) telling the
    model what the graph's terms mean (the definition resolver).
- **CV detector?** Yes, first. It is the only add-on with large, well-evidenced gains on the drawing benchmarks.
  - My unpublished experiment: YOLO doors+windows F1 0.79–0.83, against fine-tuned VLMs about 0.36–0.46 lower.
  - Fine-tuning the VLM further (SFT, then GRPO) did not close that gap.
- **Fine-tune?** Not first. Where it helps (MechVQA localisation 64 → 82, assembly 62 → 84), the benchmark is
  mechanical, the training set held about 19k in-domain questions (90% of its 20,778), and the benchmark's questions
  were filtered toward ones strong models agree on. For finding symbols, a detector beats it.

## Proving each idea before building it

Each proof checks the add-on's **output against the benchmark's answer key directly**, with no chat model in the
loop. If the add-on's output can't produce the right answer, nothing downstream will. Cheapest first:

1. **Detector on AECV counting: DONE 2026-11-07, failed as-is (see the top of this file).** The original plan was: Run the YOLO detector on the 120 AECV plans, count
   its doors and windows, and score the counts against the key. It is one class, so compare door + window totals.
   - The bar: today's best model is exact on 43% (doors) and 39% (windows).
   - The detector beats the bar → DET is proven on a benchmark it never saw. It doesn't → the reason gets learned: the
     counting rules (double leaves, window groups), resolution, or style.
2. **Room-graph answerability (half a day, free).**
   - Take the 31 AECV layout questions and 30 ArchSIBench room/route/depth questions.
   - Build the room graph by hand for those sheets, answer each question by a graph query, and check against the key.
   - This proves "with a correct graph, the answer follows". It leaves one open risk, extracting the graph from a
     raster, which can be measured separately on CubiCasa5k's room labels.
3. **Measurement answerability (half a day, free).** For 20 ArchSIBench distance/scale questions and the DrawingVQA
   quantity questions, compute the answer from the drawing's scale and geometry by hand. Then record which inputs a
   tool would need (a scale bar, dimension strings, wall lines).
4. **Table reader: already proven.** AECBench's own oracle took code-table questions from 45% to 99% when the table was
   given as text. Nothing to add.
5. **BIM layer (a day, free).** Pull the IFC-Bench lookup and aggregation questions about materials, flatten the
   material structure with IfcOpenShell, and check how many keys a flat query answers.

## What this rests on, and what it does not

- **Gains are projections.** Each add-on's fix rate is borrowed from a published ablation or from my unpublished
  experiment (named in `size_components.py`). The proofs above exist to replace those borrowed numbers with measured ones.
- **"Now" is a best-of ceiling.** It takes the best model per family, often a different model each time. A single
  model has more headroom, so the gains here are the small end of what a single model would see.
- **Families are tagged at family level.** The exception is AECV QA, tagged per question twice, once blind. One
  first-choice add-on per family understates questions that need two or three.
- **Some keys have errors** (see `../hypotheses/pilot/key_audit.csv`), so a perfect add-on can still lose a few points.
