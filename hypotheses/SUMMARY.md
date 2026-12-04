# What the pilot data say about why LLMs fail on AEC questions

2026-11-07. Hypotheses in `HYPOTHESES.md` (H1-H11), schema in `SCHEMA.md`, numbers in `pilot/`.

## In plain English

**The question.** The starting intuition was that LLMs handle "does it exist / what does it say" questions and
break on "how many / total / measure / list every" questions, and that tools fix the second kind.

**What the data show.** On drawings, the thing that predicts failure is **what the answer is drawn in**, not what
the question asks you to do with it.
- Counting printed words is about as easy as reading one: 0.87-0.91 against 0.85.
- Reading one cell of a schedule table is nearly as hard as counting drawn symbols: 0.50 against 0.43.
- On the same 24 floor plans, models count bedrooms (each one labelled in text) right 95% of the time and
  doors (drawn symbols) right 32% of the time, at the same true count. All 28 models show this gap.

Second, when models count drawn symbols they do not run a count that drops items. They **estimate**: they
over-count small plans and under-count big ones, pulled toward a typical number (27-28 of 28 models). The
familiar "accuracy collapses as the count grows" is mostly the exact-match score applied to an estimate. On
a scale-free error measure, door errors do not grow with the count.

Third, a real share of the measured failure is **the measurement itself**: wrong answer keys, categories
defined differently by the key-maker and the model, and models that do no better than always answering
"10".

**What it means.** The intuition is not wrong everywhere, but it picks the wrong axis.
- Operation still matters once evidence is held fixed. "List every" over structured data fails on omissions,
  and long text aggregation is a known bottleneck.
- But on drawings, evidence type explains about twice as much as operation.
- The literature agrees that tools help when they turn the drawing into text or structure (a text layer, a
  detector), not because a calculator fixes the sum.

**Proposal.** Before building on either story, run the four cheap separating experiments at the end of this
note. The first is a one-hour key audit. The second is an "operation ladder" (exists / count / list) over the
same boxed items. Both can be done without any paid model run.

## What the pilot data are, and are not

| source | what | size | grader |
|---|---|---|---|
| AECV-Bench use case 1 (`pilot/counting_tables.txt`) | every published model's count of doors, windows, spaces, bedrooms, toilets on 120 floor plans | 28 models × 120 plans × 5 classes = 16,740 counts (30 unusable, scored wrong; 1 model with 26 plans left out) | exact match |
| AECV-Bench use case 2 (`pilot/qa_tables.txt`, `pilot/qa_blind_tables.txt`) | 192 questions on 21 drawing sheets, tagged by operation and evidence | 29 models × 192 questions | the benchmark's LLM judge |
| Published per-category results (`pilot/LIT_RESULTS.md`) | 10 AEC benchmark papers + 7 general papers | as published | as published |

**Not in it:**
- No new model runs.
- No tool use at all in the AECV data, so nothing here measures tools directly. Tool evidence is from papers only.
- No item sizes in pixels: AECV has no boxes.
- The two AECV use cases use different graders, so their levels are not compared, only contrasts inside each.

**Tags.** The 192 questions were tagged twice:
- once by hand, with each question's score visible (**not blind**);
- once by a separate agent that saw only the questions, answers and sheets, never the scores.

They agree on the operation 95% of the time (kappa 0.94) and on the evidence 88% (kappa 0.82). Every result below
holds on both taggings; the blind one is quoted where they differ.

## Verdicts

| | hypothesis | verdict | the deciding evidence |
|---|---|---|---|
| H1 | aggregation operator drives failure | **Contradicted as stated; survives in a narrow form** | evidence explains 31% of question variance, operation 15%. Operation adds +0.04 on top of evidence (p 0.10); evidence adds +0.20 on top of operation (p 0.0005). Narrow form: "list every" and long aggregation still cost something with evidence fixed |
| H2 | omission: the model stops early | **Contradicted for counting drawn items** | over-counts dominate at small n (doors 0.49 over vs 0.19 under at n 1-4). Fitted intercept > 0 in 27/28 models. BlueprintSymVL and AEC-Bench fail by *extra* items. Survives for exhaustive lists over IFC data |
| H3 | perception: resolution, size, density | **Open: density yes, raw resolution no** | BlueprintSymVL dense regions 10-32 vs simple 72-86. Whole-image pixels do not predict door accuracy (ρ −0.05). Cutting DrawingVQA from 125 to 25 PPI costs ~5 points. No item-size data |
| H4 | estimation instead of enumeration | **Supported (new from the pilot)** | answer = a + b·n with a > 0 and b < 1 for doors, windows and spaces in 27-28/28 models. Unchanged when probable key errors are dropped. Scale-free door error flat with n |
| H5 | evidence modality (text read, graphics not) | **Supported, the strongest effect, needs refining** | count over text 0.87 vs symbols 0.43 vs tables 0.28. Same plans: labels 0.89-0.95 vs doors 0.32. AECBench table questions 45 → 99 when the table is rewritten as text. **Refinement:** tables are text and still fail, so the axis is "free-standing text" vs "anything that needs structure parsed" |
| H6 | definition and entity resolution | **Supported as a contributor; size open** | the plan explains 28-58% of signed-error variance, the model 4-15%. 35 class-plan cells (1-11 per class) where most models agree on one number the key rejects. The "5000" plan group (two of its plans checked, both labelled in Finnish): bedroom 0.57 vs 0.92-0.97 elsewhere |
| H7 | knowledge gaps | **Open; one result against** | AECV needs little knowledge. AECBench's "knowledge" failures on code tables vanish when the table is rewritten as text |
| H8 | multi-step compounding | **Open** | no step tags yet. DrawingVQA's read 80.6 → reason 55.6 mixes steps with knowledge, and its random baseline on the reason tier is 40.7 |
| H9 | measurement artifacts | **Supported, material** | wrong keys found by eye (below). 6/28 models no better than always answering "10 doors"; 11/28 no better than "5 spaces". Two-option questions 0.84 against 0.50 chance. Exact match inflates the n-effect |
| H10 | tools help by changing the evidence | **Supported by the literature; untested in the pilot** | AEC-Bench: a parsed text layer helps retrieval +18 to +32, not geometry tasks (−3.6, −0.5); text-catchable 100% vs visual-required 5%. Zoom adds +0.5 to +2.6 on counting. A retrieval + code agent scored 16-18 points *below* plain GPT-5 on Oolong |
| H11 | search scope | **Open** | no pilot data. V* and ZoomEye show visual search helps single-object questions (+12 to +28), not counting |

## Evidence against the original intuition

1. **Counting is not hard in itself.**
   - Counting printed items scores like a lookup. Blind tags: 0.87 over 12 questions against 0.86 for text
     lookups. Hand tags: 0.91 against 0.85.
   - In use case 1, at the same true count of 1-4 and on the same 24 plans, bedrooms score 0.95, toilets 0.89,
     doors 0.32 and windows 0.42. All 28 of 28 models put the label classes above doors. The operation (SUM)
     and n are the same; only the evidence differs.
2. **Lookups are not easy in themselves.**
   - A lookup in a table scores 0.50 (blind tags, 5 questions) and an argmax over a schedule 0.41.
   - AECBench's questions over code tables score 45.27% and 40.65%. The same questions with the tables rewritten
     as text score 98.94% and 87.27% (§6.2, checked against the paper text).
3. **The failure is not omission.**
   - Models over-count small plans (doors n 1-4: 49% over, 19% under).
   - BlueprintSymVL's authors report "a universal lack of precision, leading to a high rate of false positives"
     (checked), including 38-91 false positives on 25 regions that hold no target.
   - AEC-Bench's worst task, submittal review (best 23.1), fails by over-generating findings.
   - TakeoffBench: "Precision trails coverage" (checked). Agents find more of the items than they quantify correctly.
3a. **"Accuracy falls as n grows" is mostly the metric.**
   - Exact match for doors goes 0.33 → 0.23 → 0.17 → 0.09 across n 1-4, 5-8, 9-12, 13+.
   - The median |log₂(answer/truth)| goes 0.41 → 0.26 → 0.29 → 0.36: no upward trend.
   - For spaces it *improves* (0.58 → 0.26).
   - Windows are the exception (0.41 → 0.64), plausibly the "adjacent windows count as one group" rule
     compounding with n (H6).
4. **Tools do not specifically rescue the counting group.**
   - In AEC-Bench, the parsed text layer helps retrieval tasks (+18 to +32) and not the geometry-grounded ones.
   - Zooming barely moves counting (ZoomEye +0.5 to +2.6; checked for one model: +1.25 and +0.52).
   - On Oolong, a retrieval-plus-code agent scored 16-18 points below the plain model.
   - Where tools do make counting reliable, it is because they turn symbols into structure first. PIDQA: a detector
     builds a graph, then a database query counts; 0.995 with the schema and examples given, 0.127 without.
5. **The "easy" group is partly easy by construction.**
   - Two-option comparison questions score 0.84 against 0.50 chance.
   - In use case 1, toilets have a constant-guess baseline of 0.49 (most plans have one), so their 0.76 median is less
     impressive than it looks. Bedrooms (guess 0.28, median 0.88) survive the check.

## Evidence for it (it is not all wrong)

- **With evidence fixed, size still hurts.**
  - Symbol counts in use case 2: 0.53 at n ≤ 4 against 0.08 at n > 4 (4 questions).
  - Bedrooms in use case 1: 0.92 at n = 2 against 0.62 at n 5-6.
  - Toilets: 0.79 at n = 1 against 0.54 at n = 3.
- **"List every" is hard even with no pixels.**
  - IFC-Bench's authors (structured BIM data, code tools) put their lookup category below geometry because it
    "frequently requires exhaustive element lists where any omission triggers failure" (checked).
  - AECBench's list-every task over a table scores about 30.
- **In long text, aggregation is the bottleneck.** On Oolong, giving the model every item's label improves scores
  only "consistently but small" (checked): the counting is what fails.
- **Measuring stays hard even with tools.** TakeoffBench: "Continuous-measurement trades remain the hard core"
  (checked). Framing scores 38-54 and drywall 45-56, against plumbing 82-94.
- **Exactness collapses past about 4 items.** That is consistent with "VLMs are blind" (5 circles ≥ 83%, 6+ near
  zero), and with Molmo, where pointing at each item before counting beats answering directly (86.3 vs 80.2).
  Both suggest that forcing enumeration helps. That supports H4, and it is an operation-level fix.

## A working model, not a conclusion

Failure on a drawing question looks like the product of four things:
1. **evidence type:** free text ≫ tables, symbols and geometry;
2. **whether the model enumerates or estimates:** it estimates beyond about four items;
3. **whether the category means the same to the model and to the key:** rules, language, legends;
4. **measurement noise:** keys, graders, chance.

The operation enters mainly through n and through completeness ("list every"). Every link above was observed
on one benchmark of 141 drawings plus published numbers. None of it has been tested on any other set of drawings.

## Measurement problems found along the way (quote with care)

- **AECV 5000_0012** (checked by eye): the key says 0 bedrooms. Four rooms are labelled MAKUUHUONE 1-4 (Finnish for
  "bedroom"), and 79% of models say 4. This is a key error.
- **AECV 5000_0033** (checked by eye): the key says 0 bedrooms. Three rooms are labelled "huone" ("room") and have beds
  drawn in; 93% of models say 3. Under the benchmark's label-only rule the key is defensible, so this is a definition
  clash, not a key error.
- **AECV use case 1 overall:** 35 class-plan cells where at least half the models agree on one number that differs
  from the key (Space 11, Toilet 10, Bedroom 7, Door 6, Window 1). Only the two above have been looked at. The 35-plan
  "5000" group (the two checked plans are labelled in Finnish) has bedroom 0.57 and toilet 0.45 against 0.85-0.97 elsewhere.
- **AECV use case 2, found by the blind tagger:**
  - `House-Floor-Plans-12-page-1/cnt1`: the window schedule has 8 rows (marks 1-6, 8, 9), but the key says 9.
    Checked on the crop; the key appears to have read the last mark number.
  - `Rinker_051-1/sp2` and `Rinker_009-1/sp2`: the north arrow points left, but the keys assume north is up. Checked
    on the Rinker_051 crop.
  - `House-Floor-Plans-12-page-4/sp1`: the crawl-space position is reported wrong. Not checked.
- **Literature caveats:**
  - MechVQA discarded question pairs that strong models disagreed on, which biases it toward answerable items.
  - DrawingVQA's random baseline on its reason tier is 40.7.
  - IFC-Bench's paper and its dataset card give different per-category test counts.
  - AEC-Bench's 100% vs 5% split rests on 2 and 10 instances.

## Key audit (done for the label classes, 2026-11-07)

All 17 disputed bedroom and toilet cells were checked by reading the room labels on the drawing
(`pilot/key_audit.csv`; re-score in `pilot/rescore_with_audit.json`). Labels are text, which is the one thing
both the models and this checker read reliably. The 18 door, window and space disputes were **not** audited:
checking them means counting drawn shapes, the skill under test. They need a human or a tool.

| verdict | cells | what it means |
|---|---:|---|
| key wrong | 4 | e.g. 5 rooms labelled MH ("bedroom") keyed 0; two rooms labelled WC keyed 1 |
| definition clash | 10 | the key and the models used different meanings, and the benchmark's own rules allow both |
| models wrong | 3 | e.g. five MH labels, the models found four |

So **14 of the 17 disputes are not model failures.** The clashes have a pattern:
- **Toilets.** The written rule counts "Shower/Douche/Bath" rooms, but the key leaves out Finnish washrooms
  (PH/PE/PESUH) in 6 plans. The models follow the written rule.
- **Bedrooms.** The key counts beds as bedrooms on one plan and ignores them on two others.
- **Image orientation.** Three of the Finnish plans are stored upside down or mirrored.

Effect on scores (median of 28 models):
- Bedroom: 0.883 as published → 0.896 with the 4 key errors fixed → 0.912 if the clashes go the models' way.
- Toilet: 0.767 → 0.771 → 0.817.

The label classes were already the strong ones; fixing the key widens the text-vs-symbol gap (H5) slightly. It
also confirms H6: most of the "consensus wrong" cells are about meaning, not seeing.

## What would settle the open ones (cheapest first)

1. **Key audit (H6 vs H9).** Done for the 17 label cells (above). Still open: the 18 door/window/space cells and
   the 4 flagged use-case-2 questions (two of them checked).
2. **Operation ladder on boxed plans (H1 vs H3/H5, and H4).** From CubiCasa5k or FloorPlanCAD boxes, generate
   exists / count / count-in-region / list-with-positions over the same items, and crops at equal pixels per item.
   Generating it is free. Running it needs model calls, so ask before spending.
3. **Blind and constant-guess baselines for every question family (H9).** The constant guess is free (done here
   for use case 1). The blind run needs model calls.
4. **Point-then-count arm on AECV doors (H4).** If forcing the model to point at each door removes the compression
   (a → 0, b → 1), H4 is confirmed and the fix is an operation-level one after all. This needs model calls.
5. **Tool arms inside one benchmark (H10):** none / text-layer extraction / crop-zoom / detector / code, on the same
   vector PDFs.

## Limits that stay

- One drawing benchmark carries the pilot: 141 images from 6 sources in use case 1 and 21 sheets in use case 2.
  In use case 2, single sheets carry whole cells (the table cells come from 4 sheets).
- The first tagging was made with scores visible. The blind tagging reproduces it, but agreement is not
  correctness.
- "Evidence type" and "item size" are not separated in any data used here. H5 may partly be H3.
- The residual-noise exponent (T4b: 0.19-0.48) fits neither the Weber (1) nor the item-noise (0.5) model cleanly.
  The compression result (T3b) does not depend on it.
- Literature numbers marked "checked" were confirmed against the paper text. The rest are from
  `pilot/LIT_RESULTS.md`, where each carries its table and a verbatim quote, and have not been re-read.
- Circuit-VQA's paper could not be read (paywalled, no preprint), so nothing from it is used.
