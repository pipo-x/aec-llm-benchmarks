# AEC benchmarks for language and vision models: a review

A review of the public benchmarks that test language and vision models on architecture, engineering and
construction (AEC) questions: 11 benchmarks, 16,965 questions, turned into one common question format. It
says what each benchmark asks, what none of them asks, which kinds of question models fail on, and what one
attempt to beat them with a detector showed.

No benchmark's questions, drawings or answers are in this repo. The scripts download each one from its own
home.

![Two bar charts. Left: on the same 24 floor plans, models count bedrooms and toilets right far more often than doors and windows. Right: scores on sheet questions fall from printed text to drawn geometry, drawn symbols and tables.](examples/evidence_not_operation.png)
<sub>Left: 28 models counting 1 to 4 items on the same 24 AECV-Bench floor plans. Bedrooms and toilets carry a
text label; doors and windows are drawn symbols. Right: 29 models on AECV-Bench's 192 sheet questions, grouped
by where the answer sits (a second, blind tagging). The two panels use different graders, so compare bars
inside a panel only. Drawn by `scripts/make_figure.py` from the result files in `hypotheses/pilot/`.</sub>

## What it does

- **Collects** 11 public benchmarks and converts each to one JSONL file with the same ten fields
  ([SCHEMA.md](SCHEMA.md)).
- **Audits** them: what the model is given, how answers can be graded, repeats, broken keys, and how much of
  each is about finding things drawn on a sheet.
- **Tests explanations** for model failure against the per-model results one benchmark publishes
  ([hypotheses/](hypotheses/)).
- **Sizes** which add-on (detector, room graph, table reader, ...) would raise scores most, and scores one of
  them against a benchmark's answer key ([harness/](harness/)).
- **Tags** 9,198 English questions on what they need, and publishes the tags by question id
  ([question_map/](question_map/)).

I ran no chat or vision model for any of this. Every model score here is one the benchmark's authors
published.

## Findings

### 1. The 11 benchmarks

Downloaded 2026-10-27. "Questions" is the count after conversion, which is not always the paper's count.

| Benchmark | Paper | What it asks | Questions | The model is given | Licence | What it does not test |
|---|---|---|---:|---|---|---|
| [AECBench](https://github.com/ArchiAI-LAB/AECBench) | arXiv 2509.18776 | Chinese building codes and design practice at 5 levels: memorise, understand, reason, calculate, apply | 7,241 | text (Chinese) | CC BY-NC 4.0 | Drawings. Every question is text. |
| [AECV-Bench](https://github.com/AECFoundry/AECV-Bench) | arXiv 2601.04819 | Count doors, windows, spaces, bedrooms and toilets on 120 floor plans; 192 questions on 21 drawing sheets (read text, spatial, compare, count) | 312 | one floor plan or sheet image | none in the repo | Where anything is. The key holds counts and short text. Its 46 box fields are empty templates. |
| [AEC-Bench](https://github.com/nomic-ai/aec-bench) | arXiv 2603.29199 | Agent tasks on real drawing sets and specs: broken cross-references, sheet index, submittal review, spec against drawings | 196 | PDF drawing sets, specs, submittals | Apache-2.0 | Counting or finding drawn elements. It follows callouts and references across a set. |
| [CEQuest](https://github.com/mlsysx/CEQuest) | arXiv 2508.16081 | Drawing interpretation and cost estimating, as multiple choice and true/false | 164 | text | Apache-2.0 | Drawings. The questions are about drawings but show none. |
| [DrafterBench](https://github.com/Eason-Li-AIS/DrafterBench) | arXiv 2507.11527 | Agent edits to drawing PDFs from written instructions | 1,920 | text | MIT | Reading a drawing. It is graded on the code the model writes; the model never sees the PDF. |
| [IFC-Bench](https://github.com/sylvainHellin/ifc-bench) | none listed | Questions about BIM models: lookup, aggregation, geometry, missing information | 1,026 | one IFC model | CC BY 4.0 | Drawings. The input is a model file. |
| [LLM-BEM-Engineer](https://github.com/Gangjiang1/LLM-BEM-Engineer_Benchmark) | none listed | Write an EnergyPlus building energy model from a text brief | 378 | text | none in the repo | Anything gradable from the files: it has no answer key. |
| [DrawingVQA](https://github.com/joonv2/DrawingVQA) | arXiv 2607.15418 | Structural construction drawings at 3 depths: read, interpret, engineer's reasoning | 92 | one drawing image | CC BY-NC-SA 4.0 | Anything an outsider can rerun: the questions are public, the drawings are private. |
| [ArchSIBench](https://huggingface.co/datasets/ArchSIBench/ArchSIBench) | arXiv 2605.20837 | Spatial sense: distance, size, routes, view changes, drawing to real scene, layout | 3,000 | plan crops, 3D views, photos | Apache-2.0 | Full sheets. All 3,000 are multiple choice. |
| [MechVQA](https://github.com/xiaofengShi/MechVQA) | arXiv 2605.30794 | Mechanical drawings: dimensions, counting, tables, projections, assembly, drawing errors | 1,185 (850 Chinese, 335 English) | one drawing image | Apache-2.0 | Buildings. It is mechanical engineering. |
| [DesignQA](https://github.com/anniedoris/design_qa) | none listed | A Formula SAE rules document, CAD views and part drawings of a race car | 1,451 (229 with an image) | rules PDF, sometimes an image | none in the repo | Buildings. It is a race car. |

Licences are as each repo or dataset card states them, checked again on 2026-12-04 for the GitHub repos. "None in
the repo" means all rights are reserved by default. The commits are pinned in `scripts/fetch.py`.

Found, but with no public questions to convert: TakeoffBench (Handoff, arXiv 2608.15032; data on request),
Blueprint-Bench (arXiv 2509.25229; only a sample is public), FloorplanQA (its questions come from running the
authors' code, which I did not run), AEC-GenAI-Bench (a placeholder repo), ConstructionSite-10k (gated).

**What the audit found inside them** (`analysis/CHECKS.md`, `analysis/stats.json`):

- **AECBench** holds 4,695 distinct questions; 2,546 are repeats, 1,638 of them in one task. Five groups of
  identical questions carry different keys (3 multiple choice, 2 free text). Its paper says 4,800 questions; its
  repo has 7,241.
- **CEQuest**: 30 of its 101 multiple-choice answers point to an option that is not stored. Every question
  stores only 3 options.
- **AECV-Bench**: none of its 46 box fields is usable (45 are a literal template, 1 is a dummy).
- **DrawingVQA**: 91 of 92 questions hold an unfilled `<image_name>` placeholder.
- **MechVQA**: 9 repeats (same image, same question), 6 with differently written answers.
- 62% of all answers can be graded automatically (a letter, yes/no, a number, JSON); 24% are free text.

#### What this does not check

- Whether each benchmark's answer key is right, beyond the cases listed here and in finding 3.
- The drawings. Only question text, answer text, task labels and input links were read.
- Benchmarks published after 2026-11-07, or not found by a hand search. The search was not systematic.

### 2. The gap: no benchmark scores where a symbol is, and none is built on the sheet's legend

Stated as strongly as the files support, and no more:

- **No answer key among the 11 holds a position.** Answers are option letters, numbers, short or long text,
  JSON objects of counts or findings, or code. The one place a box appears is AECV-Bench's `bbox` field on 46
  questions, and none is filled. *Limit: the "0 questions answered by a box" in `analysis/stats.json` was
  written by hand after reading each answer format. It is not computed.*
- **Few questions ask a model to find or count drawn things at all.** A mapping of each benchmark's task labels
  puts 436 of 16,965 questions (2.6%) under "find or count elements": 151 in AECV-Bench, 38 in DrawingVQA, 154
  in MechVQA and 93 in DesignQA. The last two are not AEC. A stricter pass over the two AEC ones, which drops
  counts of views, notes, tables and tags, keeps **145 in AECV-Bench and 9 in DrawingVQA**.
- **None of those shows the model the symbol it should look for.** In the 154, the model gets a floor plan or a
  sheet and a class name ("doors"), with no example picture and no legend entry.
- **The legend is nearly absent from the questions.** Of 5,386 English questions in the six drawing benchmarks,
  10 contain the word "symbol" and 5 the word "legend". A text-only tagger judged that 22 of 1,905 drawing
  questions (ArchSIBench left out) need the sheet's legend to answer. Counts read off a legend's printed totals
  exist; "here is a legend entry, find every instance on the plan" does not.
- **Looking wider, three more sources ask for counts of drawn symbols**, none of them on building sheets:

  | Source | The model is given | Questions | Shown a picture of the symbol? | Positions in the key? |
  |---|---|---:|---|---|
  | BlueprintSymVL (Zenodo 17250377, CC BY 4.0) | an 860 px crop of a synthetic P&ID | 200 | yes, one example | no: a count and each instance's tag |
  | PIDQA (CC0-1.0) | a whole synthetic P&ID | 32,000 | yes, a sheet of the 32 symbols | no |
  | Circuit-VQA (test split) | a circuit diagram | 4,946 | no | not in the questions; the original release has box files, which I did not fetch |

  The closest task I found to "legend entry in, positions out" is outside buildings: the DARPA / USGS map
  feature extraction data (geological maps, doi 10.5066/P9FXSPT1), which I did not download. FloorPlanCAD and
  CubiCasa5k give every door and window as a position, but they are detection datasets, not question benchmarks.

So a model, or a tool, that can take a legend and mark every matching symbol on a sheet has no public AEC
benchmark that would show it.

![Bar chart of the 16,965 questions by what they ask: knowledge 4,656 at the top, find or count elements 436 highlighted near the bottom](examples/what_the_questions_ask.png)
<sub>Each of the 16,965 questions gets one label from its benchmark's task labels (`analysis/stats.json`).
Look at the blue bar: 436 questions, and more than half of them are mechanical or race-car drawings, not
buildings. It does not show the stricter pass (145 + 9 on building drawings), and a label says what a question
asks, not whether it shows a drawing.</sub>

#### What this does not check

- **The drawings themselves.** A sheet image can carry a legend that no question names, and a model may use it.
  This finding is about what the questions ask and what the keys can score.
- **The 22.** They come from a tagger that read question text only, never a picture. A hand check of 41 drawing
  questions matched its region set on 28.
- **The "find or count" label.** It is a judgement mapping of task labels plus keyword rules, written out in
  `scripts/analyse.py` and `scripts/count_find.py` so it can be argued with.
- **Private benchmarks** (TakeoffBench, ContractorOS) and anything I did not find.

### 3. Which questions models fail on

The starting guess was that models handle "what does it say" and break on "how many". On drawings, the
published results point somewhere else: **what predicts failure is what the answer is drawn in, more than what
the question asks you to do with it.**

**What was tested.** AECV-Bench's own published per-model answers, at its commit `e6f93644e351`, fetched
2026-11-07. Use case 1: 28 models × 120 floor plans × 5 classes, exact match. Use case 2: 29 models × 192
questions on 21 sheets, scored by the benchmark's LLM judge. The source does not record when each model was
run. The 28 models, as the benchmark names them:

`amazon_nova_2_lite_v1`, `claude_fable_5`, `claude_opus_45`, `claude_opus_46`, `claude_opus_47`,
`claude_opus_48`, `claude_sonnet_46`, `cohere_command_a_vision`, `gemini_31_pro`, `gemini_35_flash`,
`gemini_3_pro_preview`, `gemma_4_31b_it`, `glm_46v`, `grok_41_fast`, `grok_43`, `kimi_k26`, `minimax_m3`,
`mistral_large_2512`, `nvidia_nemotron_nano_12b_v2_vl`, `openai_gpt_4_vision`, `openai_gpt_52`,
`openai_gpt_53`, `openai_gpt_54`, `openai_gpt_55`, `qwen3_vl_8b_instruct`, `qwen_35_plus`, `qwen_37_plus`,
`stepfun_step_37_flash`. Use case 2 adds `nvidia_nemotron_3_nano_omni_30b`, which answered only 26 plans in
use case 1 and is left out there.

Best published scores, for scale: `gemini_35_flash` has the best mean exact count over the five classes, 0.543
(doors 0.43, windows 0.39); `claude_fable_5` has the best judged score on the sheet questions, 0.901.

| Claim | Evidence | How much it rests on |
|---|---|---|
| Counting is not hard in itself | On the same 24 plans, at the same true count of 1 to 4: bedrooms 0.95, toilets 0.89, windows 0.42, doors 0.32. All 28 models put the labelled classes above doors. | 24 plans |
| | Counting printed items scores like a text lookup: 0.87 against 0.86. | 12 and 59 questions |
| Lookups are not easy in themselves | Reading one cell of a table: 0.50. Counting drawn symbols: 0.43. Counting in a table: 0.28. | 5, 18 and 4 questions; the table questions come from 4 sheets |
| Evidence explains more than operation | Of the variance in question score, where the answer sits explains 31% and the operation 15%. Evidence adds +0.20 on top of operation (permutation p 0.0005); operation adds +0.04 on top of evidence (p 0.10). | 192 questions, 21 sheets |
| Models estimate counts; they do not drop items | Fit answer = a + b × true count per model. Doors: a > 0 in 27 of 28 models, b < 1 in 28 of 28 (medians a +1.71, b 0.70). Windows a +1.91, b 0.54. Spaces a +3.73, b 0.67. On plans with 1 to 4 doors, 49% of answers are over and 19% under. | 120 plans |
| "Accuracy falls as the count grows" is mostly the metric | Door exact match falls 0.33 → 0.23 → 0.17 → 0.09 across true counts 1-4, 5-8, 9-12, 13+. The median of \|log₂(answer / truth)\| goes 0.41 → 0.26 → 0.29 → 0.36: no upward trend. Windows are the exception (0.41 → 0.64). | 120 plans |
| Part of the measured failure is the measurement | 6 of 28 models do no better than always answering "10 doors"; 11 of 28 no better than "5 spaces". Two-option questions score 0.84 against 0.50 by chance. | 120 plans; 11 questions |
| Some answer keys are wrong or ambiguous | On 35 class-plan cells, at least half the models agree on a number the key rejects. The 17 bedroom and toilet cells were checked by reading the room labels: 4 key errors, 10 clashes of definition, 3 where the models are wrong. Fixing the 4 moves the median bedroom score 0.883 → 0.896 and toilet 0.767 → 0.771. | 17 cells checked by one reader; the 18 door, window and space cells were not checked |

One example of a key error, so the claim can be checked: on AECV-Bench plan `5000_0012` the key gives 0
bedrooms, the plan labels four rooms MAKUUHUONE 1 to 4 (Finnish for bedroom), and 79% of models answer 4.

Where the first guess still holds, with the evidence fixed: symbol counts score 0.53 at 4 or fewer items
against 0.08 above 4 (4 questions), and "list every" tasks fail on omissions even on structured BIM data,
according to IFC-Bench's authors. The full verdict on eleven hypotheses, with the published numbers from the
other benchmarks' papers, is in [hypotheses/SUMMARY.md](hypotheses/SUMMARY.md).

**Tags.** The 192 questions were tagged twice: once by hand with each question's score visible (not blind), and
once by a separate LLM agent that saw the questions, answers and sheets but no scores. They agree on the
operation 95% of the time (kappa 0.94) and on the evidence 88% (kappa 0.82). The numbers above are from the
blind tagging where the two differ.

#### What this does not check

- **Any second benchmark.** One benchmark carries all of it: 141 images, the 120 floor plans (from 6 sources)
  and the 21 sheets. Single sheets carry whole cells of the sheet-question table.
- **Tools.** No model in these results had one. Claims that tools help come from other papers only
  (`hypotheses/pilot/LIT_RESULTS.md`).
- **Item size.** AECV-Bench has no boxes, so "the answer is a drawn symbol" and "the answer is small" are not
  separated. The evidence effect may partly be a size effect.
- **The two graders against each other.** Use case 1 is exact match, use case 2 an LLM judge. Only contrasts
  inside each are used.
- **Whether the tags are right.** Two taggers agreeing is not correctness, and the second tagger was a model.
- **New model runs.** None was made. The four experiments that would settle the open hypotheses are listed at
  the end of `hypotheses/SUMMARY.md`; they need model calls.

### 4. The harness: a detector first on paper, and a frozen detector that lost

**The sizing, before any test.** 102 task families were tagged with what the answer lives in and the add-on
that targets their bottleneck (`harness/families.csv`). Each add-on's gain is the failures it reaches times a
fix rate **borrowed** from a published ablation. These are projections, not results.

| Add-on | Evidence grade | Questions it targets | Projected gain (benchmark points) |
|---|:-:|---:|---|
| Symbol detector | A | 546 | BlueprintSymVL +20–40, AECV counting +9–19, DrawingVQA +6–11 |
| Room graph | B | 954 | AECV counting +4–10, ArchSIBench +2–4 |
| Measurement tool | B | 1,841 | ArchSIBench +4–8, DrawingVQA +3–6 |
| Table reader | A | 550 | DrawingVQA +2–4, AECBench +2–3 |
| BIM query layer | C | 832 | IFC-Bench +7–18 |
| Code retrieval | C | 6,492 | CEQuest +4–10, AECBench +2–5 |
| Fine-tuning | B | 1,039 | MechVQA +2–5 (not AEC); little elsewhere |
| Text reader | A | 177 | 2 or less anywhere: text is already read well |

Grades: A = shown in an AEC benchmark or in my own experiment; B = shown in a related setting; C = plausible, not
shown. The full table and the per-benchmark stack are in [harness/SUMMARY.md](harness/SUMMARY.md).

**The one test, 2026-11-07.** A frozen door and window detector (a small YOLO point detector trained on
CubiCasa5K and FloorPlanCAD, from an unpublished experiment of mine) was scored on AECV-Bench floor plans it
never trained on. The 35 plans of AECV's "5000" group were left out: an image-hash check matched 33 of them
to CubiCasa5K. Of the other 85, 20 were used to pick the image scale and 65 were scored once. The procedure
was written down before the run.

| On 65 AECV-Bench plans, doors + windows together | Exact count | Within ±1 | Typical error |
|---|---:|---:|---:|
| The detector | **9.2%** | 24.6% | median 4, over-counts by 4.5 on average |
| Best model, `gemini_35_flash` | **32.3%** | 64.6% | median 1 |
| Median of the 28 models | 10.8% | 24.6% | MAPE 30% |

Detector minus best model, exact: **−0.231** (95% interval −0.369 to −0.092, paired bootstrap over plans). The
detector did not win. It sits at the median of the models.

![Two ranked bar charts of 28 models and the detector on 65 AECV-Bench plans: the detector, in blue, sits near the median on exact counts and on counts within one, far below the best model](examples/detector_vs_models.png)
<sub>Every model's published answers and the detector's counts on the same 65 plans, doors and windows
together, from `harness/proofs/aecv_detector_result.json`. Find the blue bar: below the median on exact counts
(9.2% against 10.8%), at it within ±1 (24.6%). It does not show doors and windows apart, AECV's counting rules
applied to the detector, or spread between runs (one run).</sub>

Why, from looking at its marks afterwards (exploratory, on the 20 calibration plans only):

- It splits one window into two marks and leaves near-duplicates. Merging close marks cut the over-count from
  +3.9 to +0.8 per plan and raised exact counts from 5% to 20%.
- AECV's counting rules group adjacent windows and count each door leaf. The detector knows neither rule.
- AECV's plans come in styles and sizes it never saw.

So the +9 to +19 points projected for AECV counting assumed a detector that works on new drawings as well as on
its own kind. This one does not yet.

#### What this does not check

- **A second run, detector or benchmark.** One detector, one run, 65 plans. Those plans are now used up for
  this detector.
- **A fair pick of the best model.** It was chosen after the fact on the same 65 plans, which favours the
  models.
- **Doors and windows apart.** The detector has one class, so only the total is scored.
- **Seeing against rules.** AECV's counting rules were not applied to the detector's marks, so part of the gap
  is a rule gap.
- **The projections.** No fix rate in the sizing table was measured here. "Best now" in that table takes the
  best model per task family, often a different model each time.
- **The detector itself.** Its weights and tiling code are not in this repo, so this run cannot be repeated
  from here. `harness/proofs/aecv_counts_score.py` scores any counter's per-plan counts the same way. Given the
  detector's per-plan counts, which are not published, it gave the table above again.

### 5. The question map: what 9,198 questions need

9,198 English questions from 13 sources (the 11 above without AECBench and MechVQA's Chinese questions, plus
BlueprintSymVL, [RedlineBench](https://huggingface.co/datasets/feichtb/redlinebench) and Togal's
[Construction's Last Exam](https://cle.togal.ai/v2/overview.html)) were tagged on 2026-11-07 by Jev
(TypeSafe, `jev-1.14.0`), from text only, for $2.40. Each question gets 9 evidence flags, 10 operation flags, a
main operation, search breadth and more ([question_map/DIMENSIONS.md](question_map/DIMENSIONS.md), written
before tagging). A fixed rule then gives each question one of 18 problem types. Five of them:

| Problem type | Questions (sources) | Best published score | Benchmark points lost |
|---|---|---:|---:|
| Count or list drawn symbols | 409 (6) | 54 | 99.7 |
| Query a BIM model | 1,026 (1) | 56 | 44.0 |
| Read printed text on the sheet | 288 (7) | 87 | 25.7 |
| Check against a code, spec or rule | 216 (5) | 57 | 19.5 |
| Measure or compare sizes and distances | 798 (5) | 74 | 11.5 |

"Best published score" takes the best model on each question's task family, so it is a ceiling no single model
reaches. Measuring looks easy only because 93% of the public "measure" questions are multiple choice. The rest
of the table, the ranking of harness parts and the outside evidence are in
[question_map/REPORT.md](question_map/REPORT.md). The tags for every question are in
`question_map/results/per_question.jsonl.gz`.

#### What this does not check

- **Pictures.** The tagger read text only. How dense or cluttered a drawing is never entered a tag.
- **Tag quality, evenly.** Against a blind second tagger (a separate LLM agent, not a human; 300 questions),
  kappa is 0.78 for the main operation and 0.69 for the symbol and geometry flags, but below 0.5 for the printed
  text, table, sheet structure and other-sheets flags, and 0.42 for outside knowledge. The first tagger says
  "yes" more often.
- **Natural groups.** The clustering planned before tagging mostly re-created the benchmarks themselves
  (silhouette about 0.3). The 18 types are a rule chosen afterwards, and the report says so.
- **Scores for three sources.** DesignQA, DrafterBench and LLM-BEM-Engineer have no points-lost figure.
- **A rerun of `question_map/scripts/analyse.py`.** I checked that the published tag files hold the same rows as
  the analysis output, and that the code-only steps before it rebuild their inputs byte for byte. I did not
  rerun the clustering for this release.

## Quick start

Nothing to download for these three:

```bash
git clone https://github.com/pipo-x/aec-llm-benchmarks
cd aec-llm-benchmarks
python -m venv .venv && source .venv/bin/activate    # Python 3.12 or newer
pip install -r requirements.txt

python scripts/check_schema.py examples/sample_questions.jsonl   # the common layout, on three made-up rows
python scripts/make_figure.py                                    # redraws the three figures
gunzip -c question_map/results/per_question.jsonl.gz | head -1   # one question's tags
```

## Rebuild everything

Each step prints what it read and wrote, and stops on zero rows.

```bash
# 1. the 11 benchmarks, from their own homes, at the commits this review used
python scripts/fetch.py
python scripts/convert.py                 # 7 text and agent benchmarks -> questions/*.jsonl
python scripts/convert_drawings.py        # 4 drawing benchmarks        -> questions/*.jsonl
python scripts/check_schema.py questions
python scripts/analyse.py                 # -> analysis/stats.json (see the note below)
python scripts/legend_words.py            # the "symbol" and "legend" word counts

# 2. the count-or-find questions, with three more sources
python scripts/fetch.py count-find
python scripts/count_find.py              # -> count_find/*.jsonl

# 3. the failure hypotheses and the harness, from AECV-Bench's published results
python scripts/fetch.py aecv-results
python scripts/aecv_baselines.py
python scripts/fetch_aecv_images.py       # 141 images, read for their pixel size only
python hypotheses/scripts/pilot_counting.py
python hypotheses/scripts/pilot_qa.py
python hypotheses/scripts/pilot_qa.py hypotheses/pilot/blind_tags.csv
python hypotheses/scripts/tag_agreement.py
python hypotheses/scripts/rescore_with_audit.py
python harness/size_components.py
python harness/proofs/aecv_counts_score.py split
python harness/proofs/aecv_counts_score.py score my_counts.json   # your own counter: {"plan id": doors + windows}

# 4. the question map
python scripts/fetch.py extras
python question_map/scripts/convert_new.py
python question_map/scripts/tag_jev.py pool
python question_map/scripts/score_map.py
python question_map/scripts/parse_contractoros.py
python question_map/scripts/contractoros_analysis.py
python question_map/scripts/analyse.py
```

Notes on rerunning:

- **Tagging again is optional.** `scripts/region_needs.py jev` and `question_map/scripts/tag_jev.py jev` call the
  TypeSafe API. They need its SDK and the `TYPESAFE_API_KEY` environment variable; the key is never written to a
  file. The published tag files stand in for both runs.
- **Some scripts write question text into tracked files.** `scripts/analyse.py`, `pilot_counting.py` and
  `question_map/scripts/analyse.py` write fuller outputs than the published copies: question templates, per-plan
  key values, example questions. Do not commit those versions. `hypotheses/README.md` lists what was removed.
- **Three sources are live web pages** (CLE, ContractorOS, DrawingVQA's rows). A rerun reads them as they are
  that day, so the numbers can move.
- `harness/proofs/aecv_leak_check.py <folder>` needs your own CubiCasa5k download. Its result is already in
  `harness/proofs/aecv_leak.json`.

## How it works

| Path | What |
|---|---|
| `scripts/fetch.py` | Downloads each source at a pinned commit into `raw/`. Download only; nothing fetched is run. |
| `scripts/convert.py`, `convert_drawings.py` | One function per benchmark, each reading `raw/` and writing the common layout. Prompt files that are Python are read with `ast`, never imported. |
| `scripts/analyse.py`, `count_find.py`, `legend_words.py`, `aecv_baselines.py` | The audit: counts, answer types, repeats, the count-or-find subset, published baselines. |
| `scripts/region_needs.py` and its two checks | Which sheet regions each drawing question needs, judged from text by Jev; a hand-check sample and a re-ask. |
| `hypotheses/` | Eleven explanations of failure, the schema to test them, and the pilot on AECV-Bench's published results. |
| `harness/` | `families.csv` (102 task families), `size_components.py` (the projection), `proofs/` (the detector test). |
| `question_map/` | The dimensions, the tagging and analysis code, the tags, and the report. |
| `analysis/` | Aggregate outputs and `CHECKS.md`, the list of numbers that were recomputed before use. |

Every script states in its docstring the dimension it leaves out, under "EXCLUDED DIMENSION".

## Data and licences

- **Code:** [Apache-2.0](LICENSE). All of it is mine. No kept script imports Ultralytics or any model library.
- **Benchmarks:** none is redistributed here, whatever its licence. Their questions, drawings and answers stay
  with their authors; see the table in finding 1 for each licence. AECBench and DrawingVQA are non-commercial.
  AECV-Bench, LLM-BEM-Engineer, DesignQA and Construction's Last Exam state no licence, so treat them as all
  rights reserved: read and evaluate locally, do not republish.
- **What is published here instead:** tags and aggregates keyed by benchmark and question id, with no question
  text, no answers and no images. Three small exceptions, each of them my own reading and not benchmark data:
  the key audit names what the room labels say on 17 AECV-Bench plans; the tag files carry each benchmark's
  task labels; and nine one-sentence category definitions are quoted from ContractorOS's public page, because
  the tagger was asked to sort questions into them.
- **Model scores:** only aggregates of what benchmark authors publish. No per-question model answer is here.
- **The detector:** not included. It was trained on CubiCasa5K (CC BY-NC 4.0) and FloorPlanCAD, which makes its
  weights research-only in any case.
- **The figures** are drawn by `scripts/make_figure.py` from this repo's own aggregate files: no benchmark
  drawing, question or answer is in them.

## Limits and what is next

- This is a review at a date. The benchmarks were read on 2026-10-27, the published results on 2026-11-07.
- Most of the weight sits on one benchmark with public per-model results, AECV-Bench. The same analysis on a
  second one would be the first thing to add.
- The detector finding is one run. The next step is the fix list (size-aware merge, a counting-rules layer,
  training data in the target style), then a fresh test on plans not used here.
- The gap in finding 2 is an opening: a public test where a model is handed a sheet with its legend and must
  mark every instance of each entry, scored on positions. Nothing here builds it.

## Credits

This review stands on the work of the benchmark authors. Please cite them, not this repo, for their data:
AECBench (arXiv 2509.18776), AECV-Bench (arXiv 2601.04819), AEC-Bench (arXiv 2603.29199), CEQuest
(arXiv 2508.16081), DrafterBench (arXiv 2507.11527), IFC-Bench, LLM-BEM-Engineer, DrawingVQA
(arXiv 2607.15418), ArchSIBench (arXiv 2605.20837), MechVQA (arXiv 2605.30794), DesignQA, BlueprintSymVL
(Results in Engineering 28, 2025, doi 10.1016/j.rineng.2025.108171), PIDQA (MAKE 7(2):39, 2025), Circuit-VQA
(ECML PKDD 2024), RedlineBench, Construction's Last Exam, and the ContractorOS benchmark pages.

Review and code by [pipo-x](https://github.com/pipo-x).
