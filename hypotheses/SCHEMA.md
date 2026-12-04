# Question schema: the dimensions that let the hypotheses compete

Each question record keeps the common layout already used in `questions/*.jsonl` (benchmark, id, question,
instruction, options, answer, inputs, language, meta) and adds the fields below. A second, per-run record holds
what a model did with the question. The machine-readable version is `schema.json`.

The rule behind the design: **every hypothesis in `HYPOTHESES.md` gets at least one field that only it predicts
moves the outcome**, and the fields that the benchmarks bundle together (op with evidence, n with density, tool
with benchmark) are recorded separately so they can be crossed. A schema with only `op` would test H1 and
nothing else. That is the trap this note exists to avoid.

## Per question

### A. What the question asks

| field | values | how filled | tests |
|---|---|---|---|
| `op_surface` | the benchmark's own label (`counting_qa`, `ocr_qa`, a cognitive level, ...) | copied | H9 (label vs reality) |
| `op_required` | `exists`, `lookup`, `list`, `where`, `yesno`, `relation`, `compare`, `count`, `sum_quantity`, `measure`, `compute`, `check`, `edit` | rule + hand check | H1 |
| `aggregation` | `none`, `or`, `and`, `sum`, `argmax`, `set` | derived from `op_required` | H1 |
| `n_true` | integer: items the answer depends on (count, list size, candidates scanned for an argmax) | from the key or the boxes | H1, H2, H4, H9 |
| `completeness_required` | bool: does one missed item make the answer wrong? | rule | H1, H2 |
| `printed_total` | bool: is the asked total already printed (legend, schedule total)? | hand / text layer | H1 vs H5 (a "count" that is really a lookup) |
| `steps` | integer: hops (find sheet → region → read → resolve → combine → compute) | hand, coarse | H8 |
| `scope` | `crop`, `view`, `sheet`, `set` + `sheets_needed` | inputs + hand | H11 |

### B. Where the answer lives

| field | values | how filled | tests |
|---|---|---|---|
| `evidence` | `text`, `table`, `symbol`, `geometry`, `structured` (IFC/BIM), `knowledge` | hand, or derived from the source layer | H5 |
| `text_tagged` | bool: does each counted/looked-up item carry its own text label? | hand / text layer | H5 vs H3 |
| `definition_load` | `none`, `named` (one word), `rules` (explicit counting rules), `legend` (bind via legend), `xref` (follow a reference) | instruction + hand | H6 |
| `label_language` | language of the drawing's labels, which may differ from the question's | hand / OCR | H6 |

### C. How hard it is to see

| field | values | how filled | tests |
|---|---|---|---|
| `input_kind` | `raster`, `vector_pdf`, `text_layer_pdf`, `ifc`, `text_only` | inputs | H3, H5, H10 |
| `image_px` | width × height of the file | read from the file | H3 |
| `px_sent` | pixels the model actually received after the provider's resize | run record | H3 |
| `item_px` | median target size in pixels (needs boxes) | boxes | H3 |
| `density` | targets per megapixel; same-class neighbours within 2 item widths | boxes | H3 |
| `lookalikes` | bool / count of confusable classes on the sheet | hand or boxes | H3, H6 |
| `occluded` | bool | benchmark meta (BlueprintSymVL) | H3 |

### D. What has to be known

| field | values | tests |
|---|---|---|
| `knowledge` | `none`, `convention` (symbol/drafting), `code` (regulation clause), `method` (calculation) | H7 |
| `knowledge_public` | bool: is the source text public and likely in pre-training? | H9 (contamination) |

### E. How it is graded

| field | values | tests |
|---|---|---|
| `answer_type` | `mc_k`, `yesno`, `integer`, `number_unit`, `span`, `free_text`, `structured`, `code` | H9 |
| `chance` | 1/k for multiple choice, 0.5 for yes/no or two named options, else null | H9 |
| `guess_baseline` | accuracy of the best constant answer for this question family, computed on the benchmark | H9 |
| `grader` | `exact`, `tolerance`, `llm_judge`, `recall_only`, `human` | H9 |
| `key_flags` | `duplicate`, `conflicting_key`, `consensus_disagree`, `option_missing`, `checked_by_eye` | H6 vs H9 |

## Per run (model × question × condition)

| field | values | tests |
|---|---|---|
| `model`, `date`, `prompt_id` | | |
| `tools_available` | set of `none`, `text_extract`, `ocr`, `crop_zoom`, `detector`, `code`, `ifc_query`, `retrieval` | H10 |
| `tools_used` | the calls actually made, in order | H10 |
| `blind` | bool: the question asked with no drawing | H9 (prior/contamination) |
| `definition_shown` | `none`, `text`, `text+examples` | H6 |
| `crop` | `full`, `tile_2x2`, `tile_4x4`, `region` | H3, H11 |
| `prediction`, `correct`, `score` | | |
| `signed_error`, `log2_ratio` | for numeric answers: answer − truth, log₂(answer/truth) | H2, H4 |
| `list_precision`, `list_recall` | for list/locate answers | H2 |

## The crossings the dataset must contain

A field is useless for a contest if it never varies apart from its rival. Each comparison below needs items
where the two fields vary independently:

| contest | must cross | where it exists | gap |
|---|---|---|---|
| H1 vs H5 | `op_required` × `evidence` | AECV use case 2 (partly: count×text 8 q, lookup×table 4 q) | an operation ladder over the same items |
| H1 (n) vs H3 (density) | `n_true` × `item_px`/`px_sent` | not crossed anywhere | crops at equal pixels per item |
| H2 vs H4 | `signed_error` at small and large `n_true` | AECV use case 1 (28 models) | none: it already decides |
| H3 vs H5 | `evidence` × `item_px`, and `text_tagged` | not crossed | tagged and untagged doors, vector vs raster |
| H6 vs H9 | `key_flags.consensus_disagree` × `checked_by_eye` | AECV use case 1 (two plans checked) | a full key audit |
| H1 without perception | `op_required` with `input_kind = ifc` | IFC-Bench categories | per-category results with and without tools |
| H8 vs H1 | `steps` × `op_required` (long lookups vs short counts) | PIDQA (simple vs spatial counting), AEC-Bench cross-references | tagged step counts |
| H10 | `tools_available` × `input_kind` × `evidence`, in one benchmark | none (tools vary only across benchmarks) | tool arms inside one benchmark |
| H9 | `grader` × the same predictions; `blind` × same questions | none | regrade + blind runs |

## Filling it

- **Free from metadata:** `op_surface`, `input_kind`, `image_px`, `answer_type`, `chance`, `grader`,
  `label_language` (mostly), `occluded`.
- **Rule then hand check:** `op_required`, `aggregation`, `completeness_required`, `evidence`, `printed_total`,
  `definition_load`. The pilot tagged 192 AECV questions by hand and had a second tagger redo them blind; their
  agreement is reported in `SUMMARY.md`.
- **Needs boxes:** `item_px`, `density`, `n_true` for generated questions. CubiCasa5k and FloorPlanCAD give
  them; AECV does not.
- **Derived after runs:** `guess_baseline`, `key_flags.consensus_disagree`, `signed_error`, `log2_ratio`.
