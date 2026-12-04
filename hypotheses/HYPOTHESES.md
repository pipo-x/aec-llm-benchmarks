# Why do LLMs fail on AEC questions? Competing explanations

Written 2026-11-07. The starting intuition: some question types (exists, lookup) suit LLMs, others (count, total,
measure, "list every") break them, and tools help the second group. That intuition names one cause (the
**operation**) and one remedy (**tools**). Below are eleven explanations that compete with it or refine it. For
each one: what it claims, what the data would show if it were true, what would refute it, and what it is
tangled up with in the benchmarks collected here. The pilot results are in `SUMMARY.md`; the schema that lets the
explanations be tested against each other is in `SCHEMA.md`.

Shorthand used below: **op** = the operation the question requires; **n** = the true number of items the answer
depends on; **evidence** = what the answer is drawn in (printed text, a table, a drawn symbol, geometry,
outside knowledge).

---

## H1. Aggregation operator (the original intuition, made precise)

**Claim.** The operator that combines per-item evidence decides success. EXISTS is an OR: it survives any
number of missed items as long as one is seen. LOOKUP reads one item. COUNT, TOTAL and LIST are SUM or SET:
every missed or extra item makes the answer wrong. So failure follows the operation, not what the items look
like.

**Supported if**
- with evidence held fixed, count/list accuracy is below lookup/exists accuracy;
- count accuracy falls with n while EXISTS accuracy stays flat or *rises* with n (more instances, more chances
  to see one). This is the sharpest test, because a perception account predicts both fall when items are hard to see;
- counting printed text items (labels, title-block names) is as hard as counting drawn symbols.

**Refuted if**
- counting printed text items is as easy as looking one up;
- a lookup of a hard-to-see item (a table cell, a symbol's identity) fails as often as counting it;
- the gap between operations disappears once evidence is held fixed.

**Tangled with.** In AEC benchmarks, counts are nearly always over drawn symbols and lookups nearly always
over printed text, so op and evidence travel together. H1 and H5 cannot be told apart unless the two are crossed.

## H2. Completeness: the model stops early (omission)

**Claim.** On "count all" and "list every" questions the model finds some items and stops. The error is
missing items.

**Supported if** counts are biased low at every n; the shortfall is a fixed fraction of n (answer ≈ p·n,
intercept 0); list recall falls below list precision; error grows with n.

**Refuted if** the model over-counts at small n; a line fitted to answers against the truth has an intercept
well above 0; precision fails as badly as recall.

**Tangled with.** H4 (estimation) also produces under-counts at large n. Only the intercept and the sign of the
error at small n separate them. Answer keys that are themselves incomplete also look like omission.

## H3. Perception: the model cannot see the item well enough

**Claim.** Items are too small, too dense, occluded, drawn like other items, or packed in tables at the pixel
size the model actually receives (providers resize images). Failure follows **pixels per item and clutter**,
whatever the operation.

**Supported if** accuracy rises with pixels per item, falls with density and look-alikes, *for lookups as much
as for counts*; cropping, zooming or tiling recovers it; the same question succeeds on a vector PDF.

**Refuted if** accuracy is flat across resolution and density with n and op fixed, or if zooming does not help.

**Tangled with.** Higher n means more items on the same sheet, so they are smaller and denser. H1's n-effect and
H3's density effect point the same way unless resolution is varied with n held fixed.

## H4. Estimation instead of enumeration (number sense, not counting)

**Claim.** The model never runs the SUM. It returns an impression of magnitude, pulled toward typical values.
It is exact only in the subitizing range (about 1-4 items) and approximate beyond.

**Supported if** answers are compressed toward the middle: over-counts on small plans and under-counts on big
ones, a fitted line `answer = a + b·n` with **a > 0 and b < 1**, crossing over at a typical n. Exactness
collapses beyond ~4.

**Refuted if** answers are unbiased with item-level noise (error spread ∝ √n), or if errors are pure omission
(a = 0).

**Tangled with.** Regression dilution: errors in the answer **key** flatten the fitted slope and lift the
intercept in exactly the same way. Plans with doubtful keys must be dropped and the fit redone.

## H5. Evidence modality: text is read, graphics are not

**Claim.** Current models are strong OCR engines and weak symbol recognisers. Any operation over printed text
works. Any operation over drawn symbols, geometry or ruled tables fails. The operation is secondary.

**Supported if** counting text labels is about as good as looking text up; looking up a table cell or a
symbol's identity is about as bad as counting symbols; within an operation, accuracy moves with evidence;
within an evidence type, accuracy barely moves with operation.

**Refuted if** within an evidence type, the operation still drives most of the variance.

**Tangled with.** H3: symbols may fail simply because they are small (H3), not because they are graphics (H5).
Separating the two needs symbols and text of matched pixel size, or the same item with and without a text tag.

## H6. Definition and entity resolution

**Claim.** The question's category does not map one-to-one onto what is drawn. Counting rules (a double leaf
is two doors; adjacent windows are one group; French doors count as windows), labels in other languages
("makuuhuone", "huone"), legends, synonyms and cross-references all have to be resolved first. The model and
the key-maker can each resolve them differently. Failure follows **how ambiguous the category is**, not how many
items there are.

**Supported if** errors are driven by the plan rather than the model (models agree with each other more than
with the key); some plans have a *consensus wrong* answer; error concentrates in classes with rules or
ambiguous names; the error does not grow with n (a fixed offset: one door read as two leaves); accuracy rises
when the definition is shown with examples.

**Refuted if** errors are idiosyncratic per model and grow with n like perception noise.

**Tangled with.** Answer-key errors (H9) look identical. A consensus-wrong cell is either the models resolving
differently from the key, or the key being wrong. Telling them apart takes a human looking at the sheet.

## H7. Knowledge gaps (codes, conventions, methods)

**Claim.** Failure comes from missing domain knowledge: code clauses, drawing conventions, what a symbol means,
cost rates, calculation methods. Nothing about reading the drawing.

**Supported if** failure persists on text-only questions; retrieval of the relevant clause fixes it; accuracy
follows how obscure or how local the knowledge is (national code vs universal convention); it does not move
with image quality.

**Refuted if** the same knowledge, asked in text, is answered correctly while the drawing version fails.

**Tangled with.** "Reasoning" and "calculation" tiers in knowledge benchmarks mix knowledge with step count
(H8). Symbol meaning sits between H6 and H7.

## H8. Execution length: errors compound over steps

**Claim.** Each step (find the sheet, find the region, read, resolve, combine, compute) succeeds with some
probability p, so accuracy ≈ p^k. Counting is just a long chain (k ≈ n). The cause is chain length, not the
SUM operator.

**Supported if** multi-hop lookups (follow a callout to another sheet, then read) fail like counts of the same
length; accuracy follows the number of steps across operations; spatial counting (count X connected to Y) is
below simple counting by roughly one step's worth.

**Refuted if** long lookups succeed while short counts fail.

**Tangled with.** H1 (counting is long) and H11 (navigation adds steps).

## H9. Answer-format and measurement artifacts

**Claim.** Part of what looks like skill or failure is the measurement. Several mechanisms:
- multiple-choice chance (1/k) and yes/no base rates;
- small-integer priors (most plans have 1 toilet);
- contamination (public code text memorised);
- grader leniency (an LLM judge) vs strictness (exact match on a count);
- recall-only graders;
- wrong or inconsistent keys.

**Supported if** "easy" categories sit close to constant-guess or no-image baselines; scores shift when the
grader changes but the answers do not; keys disagree with a strong model consensus on inspection; duplicates
carry conflicting keys.

**Refuted if** models sit far above guess and blind baselines, and results survive a change of grader.

**Tangled with.** Every other hypothesis. Exact match punishes a count of 20 more than a count of 2 at the same
relative error, so a falling exact-match curve is partly H9 even when relative error is constant.

## H10. Tools help by changing the evidence, not by fixing aggregation

**Claim** (a refinement of the intuition's remedy). Tools help when they turn the evidence into text or
structure: a PDF text layer, a vector layer, OCR, a detector, an IFC query. A calculator or code interpreter
alone does not help count symbols, because the bottleneck is upstream of the SUM.

**Supported if** tool gains concentrate where a text or vector layer exists (they help lookups there as well as
counts); tools give little gain on raster symbol counting unless the tool is a detector; agents choose text
extraction most of the time.

**Refuted if** a plain code sandbox lifts raster symbol counting, or tool gains are confined to count/total
questions regardless of modality.

**Tangled with.** Tool availability is a benchmark property (AEC-Bench, IFC-Bench are agentic; AECV is not), so
across benchmarks it is confounded with everything else. It must be varied within one benchmark.

## H11. Search scope: finding where to look

**Claim.** The answer is in a small region of a large sheet, or on another sheet. Failure comes from not finding
the region: whole-sheet inputs are long-context problems in pixel form.

**Supported if** the same question fails on the full sheet and succeeds on a crop; failure grows with sheet
size or set size at fixed operation; "where is X" questions succeed while "what does X say" fails only when X is
far from obvious anchors.

**Refuted if** crops give no gain once resolution is held equal.

**Tangled with.** H3 (cropping also raises pixels per item, so equal-resolution crops are needed) and H8.

---

## Where the explanations are confounded in the data collected here

| Benchmark | What varies inside it | What travels together (the confound) | Separates |
|---|---|---|---|
| AECV-Bench use case 1 (120 plans, 5 classes, 28 models) | class, n, plan, source | op fixed (SUM). Class bundles evidence (label vs symbol), counting rules and typical n | H1-n vs H5/H6 via matched n; H2 vs H4 via signed error; H6 via plan-vs-model variance |
| AECV-Bench use case 2 (192 q, 21 sheets, 29 models) | op, evidence, sheet | grader is an LLM judge; a few sheets carry whole cells | op vs evidence (partly crossed) |
| BlueprintSymVL (200 q) | density, look-alikes, occlusion, none-present | op fixed (count); synthetic P&ID crops | H3 within a fixed op; none-present is the EXISTS case |
| PIDQA (32,000 q) | simple vs spatial counting | synthetic, symbol sheet given | H8 (one extra relational step) |
| Circuit-VQA | count vs value vs spatial; printed vs hand-drawn | diagrams, not buildings | H1 vs H3 (hand-drawn = perception stress) |
| IFC-Bench (1,026 q) | lookup vs aggregation vs geometry vs missing | structured model, no pixels; tool use | **H1 without perception**: if aggregation still fails, H1 stands on its own |
| AEC-Bench (196 tasks) | task family, tool calls | agentic; text layer present on most PDFs | H10 (text-layer vs visual callouts) |
| AECBench (7,241 q) | cognitive level | text only, mostly multiple choice, public codes | H7, H8, H9 (chance, contamination) |
| DrawingVQA, MechVQA, ArchSIBench | depth / category | mixed | partial |
| TakeoffBench (private) | trade, item | agentic, count + measure | H2 (item recall vs precision), if obtained |

## Extra data needed to separate them

1. **An operation ladder on the same items.** Same drawing, same class: does X exist / how many X / how many X
   in this region / list every X with a position. Op varies while evidence and pixels stay fixed. This can be
   generated from detection datasets that give every instance as a box (CubiCasa5k, FloorPlanCAD), with no
   hand-writing. **Separates H1 from H3/H5.**
2. **The same item in two modalities.** A door with and without a text tag (D01); a vector PDF vs its raster.
   **Separates H5 from H3.**
3. **A resolution and crop ladder at fixed n.** Full sheet, then 2×2 and 4×4 tiles at equal pixels per item.
   **Separates H3 from H11 and from H1's n-effect.**
4. **An n ladder inside one plan.** Crop regions containing 1…k doors of the same style. **Separates the
   n-effect from plan style.**
5. **Definitions on and off.** Counting rules with drawn examples vs none; labels translated or not.
   **Tests H6.**
6. **Tool arms within one benchmark:** none / text-layer extraction / crop-zoom / detector / code sandbox.
   **Tests H10.**
7. **Baselines and grader arms.** A no-image (blind) run, a constant-guess baseline, and the same answers graded
   exact, ±1 and by a judge. **Tests H9.**
8. **Key audit.** A human look at every cell where most models agree on a different answer. **Separates H6
   (model resolves differently) from H9 (key wrong).**
