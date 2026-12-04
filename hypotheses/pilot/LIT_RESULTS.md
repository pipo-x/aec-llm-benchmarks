# Per-category results from AEC and general LLM/VLM benchmarks

Collected 2026-11-07. Read-only web research; no benchmark was run and no paid API was called.

Conventions used throughout:

- Every number comes from the paper's own full text (arXiv HTML, PDF, publisher HTML) or the authors' released files, fetched with curl and converted to text locally. The fetched papers are not part of this repo; each entry names its paper and table.
- **[READ]** = value printed in a table or sentence of the paper.
- **[CHART]** = value read by eye off a bar chart in the paper (about ±0.02). Treat it as approximate.
- **[COMPUTED]** = I computed it from the authors' released per-item files. The paper does not print it.
- **[INFERRED]** = my interpretation, not the authors'.
- Quotes are verbatim from the fetched text. Table rows are shown as `| cell | cell |` as converted from the HTML.

---

## 1. AEC-Bench (Nomic) — arXiv 2603.29199

Source read: https://arxiv.org/html/2603.29199 (v1, 31 Mar 2026, full HTML). Mankodiya, Gallik, Galanos, Mulyar.

**Set-up that matters for the tools question.** There is **no no-tools condition**. Both arms are coding-agent harnesses (Codex / Claude Code) with Bash. "H" = base harness, which already has CLI PDF tools; "H+" = H plus Nomic Parse / Embeddings (structured layout text and reference links).

> "In the base setting (H), agents operate in a sandboxed environment with terminal (Bash) access and standard utilities for navigating document space, including cli based PDF tools. Agents are also free to write and execute their own code to process documents" (§2)

> "we augment this setup with domain-specific Nomic tools (H+). In this configuration, agents are provided with structured representations of drawings, including extracted text, layout elements, and reference relationships-generated using tools like Nomic Parse and Nomic Embeddings" (§2)

Scoring: one trial per instance; partial credit. "For each task instance, we run a single trial and compute the reward directly from the verifier, without averaging over multiple runs." (§3). Instance counts are small (12–51 per task, Table 1), so a single flipped instance moves a 14-instance task by about 7 points. **[INFERRED]**

### Table 2 (verbatim) [READ]

Caption: "Table 2: AEC-Bench mean reward by task, model, and setup. Rows are grouped by benchmark category and task; each model has two columns: H (base harness) and H+ (base harness + Nomic Tools). Boldface marks the higher score for each model-task pair."

| Category | Task (n instances, Table 1) | GPT-5.4 H | H+ | GPT-5.2 H | H+ | Opus 4.6 H | H+ | Sonnet 4.6 H | H+ |
|---|---|---|---|---|---|---|---|---|---|
| Intra-Sheet | detail-technical-review (14) | 35.7 | 71.4 | 60.7 | 85.7 | 35.7 | 78.6 | 53.6 | 78.6 |
| | detail-title-accuracy (15) | 60.0 | 60.0 | 60.0 | 40.0 | 46.7 | 73.3 | 86.7 | 73.3 |
| | note-callout-accuracy (14) | 28.6 | 28.6 | 28.6 | 14.3 | 0.0 | 35.7 | 42.9 | 35.7 |
| Intra-Drawing | cross-reference-resolution (51) | 84.3 | 77.5 | 61.0 | 67.6 | 79.0 | 72.5 | 73.9 | 68.6 |
| | sheet-index-consistency (14) | 97.6 | 81.9 | 82.1 | 85.0 | 71.4 | 85.5 | 72.6 | 76.0 |
| | cross-reference-tracing (24) | 89.2 | 77.1 | 79.5 | 73.8 | 56.4 | 62.0 | 59.2 | 69.3 |
| Intra-Project | spec-drawing-sync (16) | 55.0 | 71.8 | 44.0 | 50.0 | 29.0 | 51.3 | 26.0 | 64.1 |
| | drawing-navigation (12) | 66.7 | 100.0 | 83.3 | 83.3 | 75.0 | 100.0 | 75.0 | 91.7 |
| | submittal-review (36) | 15.0 | 19.0 | 11.8 | 19.0 | 17.1 | 16.7 | 6.5 | 23.1 |

Task descriptions (Table 1, verbatim): cross-reference-tracing = "Find all source locations referencing a given target detail." (the one "list every" task); note-callout-accuracy = "Verify whether callout text correctly describes the referenced element."; submittal-review = "Evaluate submittals for compliance with specs and drawings."

### Average H→H+ deltas stated in §4 [READ]

> "In the detail-technical-review, performance improves by an average of +32.2% points across models. Similar gains are observed for spec-drawing-sync +20.8% and drawing-navigation +18.75%" (§4)

> "note-callout-accuracy decreases on average by -3.6\% points across models, while cross-reference-resolution drops by approximately -2.4\% points, sheet-index-consistency by -0.1\% points, and cross-reference-tracing shows an average degradation of -0.53\% , indicating that parse does not substantially resolve the need for exhaustive traversal." (§4)

Note: the "list every" task (cross-reference-tracing) is among the **highest** H scores (GPT-5.4 89.2) and parsing does not help it. **[READ from Table 2; interpretation INFERRED]**

### Which tools the agents used [READ]

> "Codex-based agents (GPT-5.2/5.4) rely entirely on Bash (100% of interactions) ... Claude-based agents exhibit slightly more diversity (53% Bash, 35% Read) ... Across all models, 77% of trajectories invoke pdftotext, indicating strong convergence toward a pdftotext extraction pipeline; while this enables efficient keyword-based search, it collapses spatial layout and geometric relationships into linear text, discarding critical visual structure. Codex agents also rely heavily on rasterization via pdftoppm (96% of runs), whereas Claude agents use it far less frequently (32% of runs). Yet, this increased use of image rendering does not lead to better performance on visually grounded tasks." (§4)

### Text-catchable vs visual-required callouts [READ]

> "note-callout-accuracy when accounting for all 14 instances across 4 models (56 total runs), which separate into three categories: text-catchable cases (2 instances), visual-required cases (10 instances), and clean cases (2 instances). Restricting the analysis to defect-detection cases reveals a sharp performance divergence. Text-catchable instances achieve near-perfect performance (mean reward 100%), while visual-required instances achieve only 5%, with meaningful outputs observed primarily from Claude Sonnet and no success from other models." (§4)

Small n: 2 text-catchable instances × 4 models = 8 runs vs 10 × 4 = 40 runs. **[INFERRED from the quoted counts]**

### Submittal review: over-generation [READ]

> "consistently low performance across all models and setups (best reward 23.1), even when a parse is available ... agents tend to over-generate findings, leading to a high rate of false positives." (§4)

Bearing on the explanations **[INFERRED]**: the same agents score 100% on text-catchable and 5% on visual-required versions of one task. That is a modality split, not a counting/aggregation split. The text/parse tool helps retrieval-heavy tasks (+18 to +32) and does not help geometry-grounded ones. The low task, submittal review, fails by *extra* items (false positives), not missed items.

---

## 2. AECV-Bench — arXiv 2601.04819

Source read: https://arxiv.org/pdf/2601.04819 (PDF, dated 05-01-2026; the arXiv HTML returned 404). Kondratenko, Birhane, Hsain, Maciocci (AECFoundry). Also the released per-plan predictions at https://github.com/AECFoundry/AECV-Bench (`benchmark_result_object_counting/*.csv`).

Set-up: 120 floor plans, counts of 4 classes; 192 QA pairs over 21 drawings in 4 categories. Single raster PNG per item, no tools.

> "All evaluations use rasterized PNG images of drawings rather than native CAD or BIM formats (DWG, RVT, IFC)." (§6 Limitations)

### Table 1, object counting exact-match [READ]

Caption: "Table 1: Object counting per-field accuracy/recall for MMLMs & VLMs"

| Model | Mean | Door | Window | Bedroom | Toilet |
|---|---|---|---|---|---|
| Google Gemini 3 Pro | 0.51 | 0.39 | 0.34 | 0.89 | 0.82 |
| OpenAI GPT-5.2 | 0.49 | 0.28 | 0.27 | 0.91 | 0.76 |
| Claude Opus 4.5 | 0.42 | 0.16 | 0.16 | 0.91 | 0.76 |
| Grok 4.1 Fast | 0.37 | 0.09 | 0.17 | 0.73 | 0.67 |
| Amazon Nova 2 Lite v1 | 0.32 | 0.09 | 0.06 | 0.65 | 0.70 |
| Cohere Command A Vision | 0.29 | 0.10 | 0.08 | 0.60 | 0.55 |
| GLM-4.6V | 0.39 | 0.09 | 0.03 | 0.79 | 0.82 |
| Qwen3-VL-8B Instruct | 0.39 | 0.09 | 0.10 | 0.76 | 0.81 |
| NVIDIA Nemotron Nano 12B v2 VL | 0.38 | 0.12 | 0.18 | 0.70 | 0.75 |
| Mistral Large 3 | 0.32 | 0.10 | 0.09 | 0.74 | 0.46 |

### Table 2, MAPE (%) [READ]

Caption: "Table 2: Object counting per-field MAPE for MMLMs & VLMs". Top three rows: Gemini 3 Pro mean 16.0 (Door 15.0, Window 20.4, Bedroom 4.8, Toilet 11.9); GPT-5.2 19.4 (20.0, 24.7, 4.6, 18.1); Claude Opus 4.5 24.9 (30.7, 37.3, 2.8, 21.1).

### Authors' explanation of the class gap [READ]

> "categories that are typically anchored by textual cues – notably bedrooms and toilets – tend to perform better than doors and windows. A plausible explanation is that many toilet and bedroom instances are room-based concepts that are frequently explicitly labeled (e.g., “Toilet,” “Bath”, “W.C”, “Bedroom,” room tags), allowing models to fall back on OCR and tag-based reasoning." (§4.2)

> "Models frequently misinterpret door swings, confuse windows with openings or façade elements, hallucinate fixtures, or miss instances in dense regions" (§4.1.1)

### Count-size breakdown — NOT in the paper; computed from released predictions [COMPUTED]

The paper has no analysis of error against count size or image resolution (searched the text for "resolution", "dense", "pixel": only the passing mentions above). I computed exact-match by ground-truth count from the released per-plan CSVs. Consistency check: my whole-set door/window figures reproduce Table 1 for GPT-5.2 (0.28/0.27) and Opus 4.5 (0.16/0.16). For Gemini I get 0.40/0.34 against the printed 0.39/0.34, and toilet 0.83 against 0.82.

Door exact-match by ground-truth door count (n plans per bucket: 0–2: 10, 3–5: 23, 6–9: 32, 10–14: 36, 15+: 19):

| Model | GT 0–2 | 3–5 | 6–9 | 10–14 | 15+ | under / over (all 120) |
|---|---|---|---|---|---|---|
| Gemini 3 Pro | 0.80 | 0.48 | 0.44 | 0.36 | 0.11 | 40 / 32 |
| GPT-5.2 | 0.50 | 0.26 | 0.34 | 0.22 | 0.16 | 43 / 44 |
| Claude Opus 4.5 | 0.20 | 0.13 | 0.22 | 0.19 | 0.00 | 53 / 48 |
| GPT-5.5 (later run in repo, not in paper) | 0.80 | 0.35 | 0.31 | 0.25 | 0.05 | 44 / 40 |

Window exact-match by ground-truth window count (n: 0–2: 7, 3–5: 26, 6–9: 35, 10–14: 35, 15+: 17):

| Model | GT 0–2 | 3–5 | 6–9 | 10–14 | 15+ | under / over |
|---|---|---|---|---|---|---|
| Gemini 3 Pro | 0.71 | 0.54 | 0.46 | 0.09 | 0.18 | 41 / 38 |
| GPT-5.2 | 0.57 | 0.62 | 0.26 | 0.09 | 0.00 | 65 / 23 |
| Claude Opus 4.5 | 0.14 | 0.35 | 0.17 | 0.00 | 0.18 | 76 / 25 |

Bedroom and toilet counts are small: toilet GT is 0–2 in 109 of 120 plans, bedroom GT is 0–2 or 3–5 in 119 of 120. At GT 3–5 toilets, all three paper models fall to 0.55 (n=11). **[COMPUTED]** **The paper's "text-anchored" explanation for bedroom/toilet is therefore confounded with count size**: the easy classes are also the classes with small counts. **[INFERRED]** At high counts, misses outnumber extras (Gemini doors at GT 15+: 15 under vs 2 over; GPT-5.2 windows at GT 10–14: 28 under vs 4 over). **[COMPUTED]**

### QA by category (Fig 6, bar chart only) [CHART]

The per-category QA numbers are printed only as a bar chart, "Fig 6: QA performance by QA type" (PDF p.16). The released QA CSVs hold model answers but no correctness column, so they cannot be checked. Approximate readings:

| Model | Spatial | OCR | Comparative | Counting |
|---|---|---|---|---|
| Gemini 3 | ~0.76 | ~0.95 | ~0.95 | ~0.69 |
| GPT-5.2 | ~0.78 | ~0.86 | ~0.72 | ~0.76 |
| Claude Opus 4.5 | ~0.71 | ~0.88 | ~0.70 | ~0.50 |
| GLM-4.6V | ~0.71 | ~0.88 | ~0.64 | ~0.52 |
| Grok 4.1 Fast | ~0.41 | ~0.21 | ~0.45 | ~0.21 |

Authors' own summary [READ]:

> "Text extraction (OCR) tends to be the strongest category across top models (0.7-0.95), while spatial reasoning is reliably mid-range (0.6 to high-0.7), and instance counting remains the most error-prone component of the QA suite. Comparative reasoning typically lands between OCR and spatial reasoning" (§4.1.2)

Caveat **[CHART]**: in the chart GPT-5.2's counting bar (~0.76) is level with or above its spatial and comparative bars, and Gemini's comparative bar equals its OCR bar. "Counting is lowest" holds for most models but not every one.

---

## 3. DrawingVQA — arXiv 2607.15418

Source read: https://arxiv.org/html/2607.15418 (full HTML including appendices). 33 Issued-for-Construction structural drawings, 92 QA (90 multiple-choice, 2 open), zero-shot chain-of-thought, no tools.

Category shares (Table 1, "DrawingVQA statistics") [READ]: Reasoning level "(Perceptual:Contextual:Expert-Reasoning) 36.96%:33.70%:29.35%"; Construction-Eng. dimensions include "Quantity takeoff 6.70%" and "Compliance check 3.91%". The QTO cell values (41.7, 33.3, 25.0, 8.3, 0.0) are consistent with about 12 QTO items. **[INFERRED]** Per-cell n is small throughout.

### Table 2 (selected rows) [READ]

Caption: "Table 2: Model Performance with Reasoning, MLLM, and Construction Metrics. MLLM Dimensions (VP: Visual Perception, K: Knowledge, R: Reasoning, OCR: Optical Character Recognition); Construction Eng. Domain Aspects (Adm.: Administration, EI: Element Identification, LU: Domain Language Understanding, DR: Dimensional Recognition, SU: Design Semantic Understanding, QTO: Quantity Take Off, Comp.: Compliance)."

| Model | Overall | R1 read | R2 interpret | R3 reason | VP | K | R | OCR | Adm. | EI | LU | DR | SU | QTO | Comp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-4o | 48.9 | 61.3 | 44.1 | 40.7 | 47.1 | 59.4 | 44.3 | 48.7 | 56.3 | 32.4 | 70.8 | 41.9 | 50.0 | 25.0 | 42.9 |
| o3 | 58.7 | 64.5 | 61.8 | 48.2 | 58.8 | 65.6 | 54.1 | 59.2 | 62.5 | 56.8 | 54.2 | 48.4 | 61.5 | 25.0 | 42.9 |
| Gemini-2.5-pro | 71.7 | 80.6 | 76.5 | 55.6 | 67.6 | 78.1 | 67.2 | 72.4 | 87.5 | 56.8 | 79.2 | 67.7 | 75.0 | 41.7 | 57.1 |
| Gemini-2.5-flash | 66.3 | 77.4 | 73.5 | 44.4 | 64.7 | 81.2 | 57.4 | 63.2 | 87.5 | 51.4 | 79.2 | 51.6 | 67.3 | 33.3 | 71.4 |
| Claude-4.5-Sonnet | 57.6 | 64.5 | 64.7 | 40.7 | 58.8 | 59.4 | 57.9 | 54.1 | 68.8 | 48.7 | 66.7 | 41.9 | 57.7 | 41.7 | 57.1 |
| Qwen3-VL-8B | 53.3 | 51.6 | 61.8 | 44.4 | 50.0 | 53.1 | 45.9 | 55.3 | 81.2 | 40.5 | 66.7 | 45.2 | 46.2 | 33.3 | 42.9 |
| LLaVA-OneVision-1.5-8B | 40.2 | 61.3 | 41.2 | 14.8 | 38.2 | 46.9 | 31.1 | 39.5 | 43.8 | 24.3 | 62.5 | 25.8 | 42.3 | 0.0 | 0.0 |
| Random | 27.2 | 25.8 | 17.7 | 40.7 | 23.5 | 37.5 | 27.9 | 29.0 | 37.5 | 18.9 | 29.2 | 29.0 | 23.0 | 16.6 | 42.8 |
| Human (avg) | 68.4 | 75.6 | 72.6 | 59.9 | 75.8 | 81.4 | 84.9 | 75.0 | 46.8 | 71.9 | 82.7 | 82.1 | 99.2 | 83.3 | 66.2 |
| Professionals | 94.9 | 90.0 | 85.0 | 93.3 | 89.1 | 95.6 | 96.0 | 96.0 | 46.7 | 96.0 | 95.6 | 96.0 | 100.0 | 96.6 | 90.0 |

Human scores come from a 20-question subset, not all 92: "We randomly selected a subset of 20 QA pairs from our test set, stratified across the three reasoning depths (4 Perceptual, 8 Contextual, 8 Expert)." (§4.1)

Note: the Random row scores 40.7 on R3, the same as GPT-4o and Claude-4.5-Sonnet. **[READ]** R3 is therefore at chance for several models.

> "the most significant weakness for all MLLMs is Quantity Take Off (QTO). With the top model (Gemini-2.5-pro) scoring only 41.7 and several models near 0.0, this task remains a major challenge. This difficulty is likely attributable to MLLMs’ limitations in precise spatial grounding and the inability to accurately decompose and count objects in dense, large-scale engineering drawings." (§4.2)

> "Models consistently excel in the Knowledge (K) dimension, with Gemini-2.5-flash (81.2) and Gemini-2.5-pro (78.1) achieving the highest scores." (§4.2)

### Counting failure described as a perception derail, not a plan failure [READ]

> "when asked to count columns along a specific grid line (e.g., ”grid line Q”), the model’s CoT would correctly state the plan ... However, the final count would be incorrect because the model visually “derailed” while tracing, misidentifying the line or “hallucinating” intersections that were not present." (§5)

> "When a model must search across multiple details for a governing reference, it often stops after identifying the first plausible link and fails to perform a complete visual scan." (§5)

### Text-only ablation (guessability / contamination) [READ]

Caption: "Table 11: Text-Only Ablation Study. Value is a percentage." Columns: multimodal, text-only, drop, refusal %.

| Model | Image+Text | Text-only | Drop | Refused |
|---|---|---|---|---|
| GPT-4o | 48.9 | 31.5 | 17.4 | 15.2 |
| o3 | 58.7 | 29.5 | 29.2 | 1.1 |
| Gemini-2.5-pro | 71.7 | 37.0 | 34.7 | 13.0 |
| Gemini-2.5-flash | 66.3 | 9.8 | 56.5 | 55.4 |
| Claude-4.5-Sonnet | 57.6 | 35.9 | 21.7 | 2.2 |
| InternVL3.5-30B-A3B | 41.3 | 37.0 | 4.3 | 3.3 |
| Random | 27.2 | – | – | – |

> "when text-only models answer correctly, they often rely on hallucinations (inventing scenarios), bias toward specific answers (e.g., defaulting to “True” on binary questions), or exploit domain priors (e.g., guessing typical quantities of drawing notes)." (App. F.5)

Text-only accuracy of 30–37% sits above the 27.2% random baseline for several models, so a few points are guessable without the image. **[INFERRED]** Contamination: the authors state the drawings are from private projects and the QA was written in late 2025 (App. D.5). That is their claim, not a test.

### Resolution ablation [READ]

Caption: "Table 13: Ablation study on image resolution (Accuracy %)."

| Model | 125 PPI | 100 | 75 | 50 | 25 PPI |
|---|---|---|---|---|---|
| Gemini-2.5-pro | 71.7 | 71.7 | 68.5 | 69.6 | 64.1 |
| Gemini-2.5-flash | 58.7 | 66.3 | 65.2 | 57.6 | 56.5 |
| o3 | 60.0 | 58.7 | 55.4 | 56.5 | 57.6 |
| Claude-4.5-Sonnet | 55.4 | 57.6 | 56.5 | 51.1 | 55.4 |
| Average (8 models) | 55.3 | 55.7 | 53.9 | 51.5 | 50.8 |

Median sheet sizes are 6000×4500 px at 125 PPI and 1200×900 px at 25 PPI (Table 12). > "model performance generally correlates with increased resolution. However, the accuracy gains plateau beyond 100 PPI" (App. F.7). A 25-fold cut in pixel count costs about 5 points on average. **[INFERRED from Tables 12–13]** Full-sheet inputs are probably downsampled by the provider APIs anyway. **[INFERRED, not tested in the paper]**

### Vector-PDF input (a tool that changes modality) [READ]

Caption: "Table 15: Ablation Study on PDF Hybrid setting." Raster → PDF hybrid: GPT-4o 48.9 → 54.3 (+5.4); o3 58.7 → 64.1 (+5.4); Gemini-2.5-pro 71.7 → 66.3 (−5.4); Gemini-2.5-flash 66.3 → 51.1 (−15.2); Claude-4.5-Sonnet 57.6 → 56.5 (−1.1); Claude-4.5-Haiku 54.3 → 54.3 (0.0).

> "In queries such as “How many columns are located along vertical grid line Q?”, MLLMs in the PDF setting frequently fail despite the text “Q” and adjacent lines being machine-readable. The models appear to perceive the text and lines as disjointed lists of data rather than a spatially coherent map" (App. F.9)

### Answer-format checks [READ]

- Option shuffle (Table 14): average 49.4 → 49.5.
- MCQ vs open-ended on a 20-item subset: "no statistically significant difference in accuracy (paired t-test, p=0.09 )" (App. D.6).

### Knowledge prior overriding the image [READ]

> "the standard “all-around” circle symbol was intentionally removed from the welding notation ... Despite the explicit visual absence of this symbol, models selected the “all-around weld” option." (App. G.7)

---

## 4. AECBench (Liang et al.) — arXiv 2509.18776

Source read: https://arxiv.org/html/2509.18776 (full HTML). Text-only LLMs, 4,800 questions, 23 tasks over five cognitive levels. One-shot prompting, OpenCompass. Published as Advanced Engineering Informatics 71, 104314 (citation as given in the AEC-Bench reference list).

### Table 2, per task (selected columns) [READ]

Caption: "Table 2: Evaluation results". Footnote: "All multiple-choice questions are evaluated using accuracy as the metric. For the classification task (Task 5-1-1), the evaluation metric is F1. For Tasks 5-1-4 and 5-1-5, Soft-F1 is used ... F0.5 ... for Task 5-1-2. For evaluation tasks (Tasks 5-2-1 and 5-2-2), Kendall rank correlation coefficient". Levels 1–4 are all 4-option multiple choice (chance = 25).

| Task | Name (from §3.2) | DeepSeek-R1 | DeepSeek-V3 | GPT-4o | o3-mini |
|---|---|---|---|---|---|
| 1-1 | Code Memorization & Retrieval | 87.27 | 83.64 | 67.27 | 63.64 |
| 1-2 | Terminology Memorization | 98 | 98 | 97.5 | 95 |
| 1-3 | Abbreviation Memorization | 87.22 | 83.89 | 78.33 | 86.11 |
| 2-1 | Code Provision Interpretation | 84.02 | 78.34 | 60.05 | 54.06 |
| 2-2 | Design Literacy Q&A | 89.70 | 88.48 | 80.00 | 70.91 |
| 2-3 | Code Provision Interpretation (Tabular data) | 63.49 | 52.38 | 44.44 | 39.68 |
| 3-1 | Design Decision Formulation | 82.60 | 75.52 | 60.77 | 60.47 |
| 3-2 | Building Type Inference | 91.00 | 90.00 | 85.50 | 82.50 |
| 3-3 | Design Decision Formulation (Tabular Data) | 53.94 | 32.68 | 39.76 | 42.91 |
| 4-1 | Calculation in Architectural Design | 78.84 | 57.67 | 39.68 | 51.32 |
| 4-2 | Calculation in MEP Design | 96.15 | 88.46 | 65.38 | 92.31 |
| 4-3 | Calculation in Construction | 85.25 | 86.89 | 59.02 | 75.41 |
| 4-4 | Calculation in Engineering Economics | 66.10 | 55.93 | 50.85 | 44.07 |
| 5-1-3 | Compliance Checking | 52.49 | 34.87 | 42.91 | 48.66 |
| 5-1-4 | Brand Compliance Verification ("detect and report all ... deviations", Soft-F1) | 29.73 | 30.66 | 31.09 | 29.95 |
| 5-1-5 | Information Extraction ("extract every entity mention", Soft-F1) | 70.48 | 73.10 | 68.43 | 69.12 |
| 5-3-1 | Conceptual Design Proposal Generation | 50.28* | 36.33 | 19.33 | 29.11 |

### Per-level means [COMPUTED from Table 2; the paper shows level averages only as lines on Figs 8–9]

| Level | Mean of 9 models | DeepSeek-R1 | GPT-4o |
|---|---|---|---|
| 1 Memorization (3 tasks) | 83.3 | 90.8 | 81.0 |
| 2 Understanding (3) | 65.8 | 79.1 | 61.5 |
| 3 Reasoning (3) | 65.1 | 75.8 | 62.0 |
| 4 Calculation (4) | 60.0 | 81.6 | 53.7 |
| 5-1 Analysis (5, mixed metrics) | 61.3 | 60.6 | 65.1 |
| 5-2 Evaluation (2, Kendall τ×100) | 46.2 | 54.8 | 40.4 |
| 5-3 Creation (3, LLM-judge) | 36.6 | 48.6 | 29.3 |

Level 5 mixes metrics, so its means are not comparable with levels 1–4. **[INFERRED]**

### Tables, not reasoning, drive the Level 2–3 dips [READ]

Caption: "Table 3: Performance comparison of two context formatting approaches". Approach 1 = expert natural-language rewrite of the code table; Approach 2 = GPT-4.1 converts the table image to HTML.

> "The average accuracies on these two tasks improved from a baseline of 45.27% and 40.65% to 98.94% and 87.27% with Approach #1, and to 72.67% and 68.24% with Approach #2, respectively. These significant improvements also suggest that the decline stems from the model’s inability to properly encode knowledge from the code tables." (§6.2)

Example rows: GPT-4o Task 2-3 44.44 → 97.88 (Appr. 1) / 74.6 (Appr. 2); Task 3-3 39.76 → 91.73 / 72.83.

### Knowledge present but not applied in long tasks [READ]

> "it consistently failed to determine the correct seismic grade when generating a full design proposal. However, the model could accurately provide the very same seismic grade when asked for it in a direct, isolated query. This proves the model’s failure is not a knowledge deficit but an application deficit." (§5.3.1)

> "the lower scores in architectural design calculation (Task 4-1) and engineering economics calculation (Task 4-4) are attributable to the multi-step analysis and complex computations these problems require" (§5.3.2)

> "An analysis of Task 3-3 indicates that its correct option often exhibits high semantic similarity with the question stem, primarily because of shared keywords. Consequently, successfully completing this task may not strictly require inductive reasoning." (§5.3.2) This is a guessability flag stated by the authors.

Bearing on the explanations **[INFERRED]**:
- The two "list every" tasks split by input form: 5-1-4 (over a table) scores about 30 and 5-1-5 (over long text) about 70. Exhaustive listing is not uniformly hard; the table format is the variable.
- The tabular dips (2-3, 3-3) largely disappear once the table is given as text (Table 3). That is the modality explanation in a text-only setting.

---

## 5. CEQuest — arXiv 2508.16081

Source read: https://arxiv.org/html/2508.16081 (full HTML). 164 text-only questions: "101 (62%) multiple-choice questions, which offer three to six labeled answer options, and 63 (38%) TRUE/FALSE questions" (§2.2). Five subject areas, including "Quantity Takeoff and Estimating".

**No per-category results are published.** The five subject areas appear only as a distribution figure (Fig 2). Table 2 gives overall accuracy only [READ]: Gemma3:4b 61.83 ± 0.30; Phi4:14b 64.02 ± 0.55; LLaVA:34b 62.56 ± 1.06; Llama 3.3:70b 65.37 ± 0.60; GPT-4.1 75.37 ± 1.13. Caption: "Table 2. Performance of SOTA LLMs on CEQuest".

Guessability: with 38% true/false items and 3–6 options on the rest, chance is roughly 40%. **[INFERRED]** Every model sits 20–35 points above that.

One knowledge-vs-arithmetic example [READ]:

> "in Q23, the calculated volume of the concrete slab is 5.33 cubic yards (cy), and most LLMs (i.e., Phi4, LLaVA, and GPT-4.1) incorrectly selected Option B (5 cy), favoring the closest integer. However, in professional construction estimating practice, such quantities are typically rounded up" (§3)

The arithmetic was right; the failure was a missing estimating convention. **[INFERRED]**

---

## 6. MechVQA — arXiv 2605.30794

Source read: https://arxiv.org/html/2605.30794 (full HTML). Mechanical drawings, 20,778 QA, test split 1/10, single image, LLM-judged accuracy.

> "All baselines are evaluated under the same protocol on MechVQA without external tools, retrieval, or additional domain adaptation." (§5.1)

### Table 2 (selected rows) [READ]

Caption: "Table 2: Evaluation results of MechVQA on open-source, closed-source MLLMs and our MechVL models." Subtasks: Recognition = IC Identification & Counting, DA Dimension & Annotation, TT Text & Table, IL Item Localization; Reasoning = SU Structure Understanding, GC Geometric Calculation, AR Assembly Relationship, PM Projection & Multi-view; Judging = AD Anomaly Detection, CJ Consistency Judgment.

| Model | IC | DA | TT | IL | SU | GC | AR | PM | AD | CJ | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-4o | 62.79 | 75.90 | 81.82 | 40.29 | 64.58 | 63.41 | 48.00 | 44.00 | 53.06 | 66.67 | 63.06 |
| GPT-5 | 69.77 | 84.99 | 93.18 | 62.59 | 79.17 | 73.58 | 60.00 | 60.00 | 71.02 | 70.67 | 75.44 |
| Gemini-3-Pro-Preview | 76.74 | 87.74 | 97.73 | 64.03 | 52.08 | 73.58 | 46.00 | 58.00 | 78.37 | 82.67 | 77.28 |
| Claude-Sonnet-4.5 | 67.44 | 78.65 | 97.73 | 56.12 | 70.83 | 75.20 | 62.00 | 54.00 | 64.90 | 64.00 | 71.20 |
| GLM-4.6V | 88.37 | 86.68 | 97.73 | 63.31 | 77.08 | 82.93 | 60.00 | 62.00 | 74.29 | 69.33 | 78.91 |
| MechVL-4B-RL (fine-tuned) | 88.37 | 90.70 | 97.73 | 82.01 | 83.33 | 76.83 | 84.00 | 64.00 | 86.94 | 78.67 | 84.85 |

In this benchmark counting (IC) is *not* the weakest subtask. Text & Table is highest (93–98 for frontier models). Item Localization, Assembly Relationship and Projection & Multi-view are lowest. **[READ from Table 2]** IC has a small test n: the values 62.79 / 69.77 / 76.74 / 88.37 are multiples of 1/43. **[INFERRED]**

**Benchmark-construction bias relevant to guessability** [READ]:

> "After question validation, we answer each remaining question with multiple strong models and perform semantic majority voting; question-answer pairs without a clear majority agreement are discarded." (§3.3)

Questions that strong models could not agree on were removed, so the counting items that survive are biased toward ones models can already do. **[INFERRED]**

> "Since MechVQA is built from public sources, absolute contamination cannot be ruled out" (§3.4)

Difficulty (Fig 3, numbers given in text only for MechVL and one baseline) [READ]: "MechVL-4B-RL ... reaching 94% (easy), 79% (medium), and 75% (hard)" and "the strongest closed-source baseline on the hard subset (Qwen3-VL-Plus, 66%)" (§5.2).

---

## 7. ArchSIBench — arXiv 2605.20837

Source read: https://arxiv.org/html/2605.20837 (full HTML). 3,000 four-option multiple-choice questions (chance 25), 17 subtasks, zero-shot, single (merged) image, letter-only answers. **No counting subtask.** Its measuring-like subtask is Absolute-Distance ("estimate the exact distance between two spaces or objects"), and its multi-step one is Topological-Depth ("determine the topological depth of the specified spaces").

### Table 1 (selected subtasks) [READ]

Caption: "Table 1: Performance of various models on ArchSIBench."

| Model | Avg | Rel. Dist | Rel. Size | Rel. Posi | **Abs. Dist** | Room-to-Room | Route Plan | Func. Spec | Group by Use | **Topo. Depth** |
|---|---|---|---|---|---|---|---|---|---|---|
| Human (arch. background) | 89.2 | 87.0 | 95.1 | 96.0 | 69.0 | 86.7 | 99.0 | 92.0 | 90.0 | 93.0 |
| Human (no arch. background) | 85.1 | 79.0 | 90.7 | 93.3 | 68.0 | 86.7 | 96.0 | 88.0 | 94.0 | 93.0 |
| GPT-5.2 | 53.5 | 44.8 | 54.9 | 41.0 | 51.5 | 40.7 | 62.7 | 92.0 | 43.0 | 24.0 |
| GPT-5.4 | 53.8 | 48.5 | 54.0 | 38.3 | 56.5 | 46.7 | 74.0 | 90.0 | 45.0 | 30.0 |
| Claude-Opus-4.6 | 53.3 | 49.0 | 55.8 | 45.0 | 56.0 | 35.3 | 69.3 | 90.0 | 48.0 | 31.0 |
| Gemini-3-pro | 77.9 | 67.0 | 82.0 | 77.3 | 62.0 | 85.3 | 86.0 | 98.0 | 91.0 | 64.0 |
| LLaVA-1.6-Vicuna-7B | 28.0 | 30.5 | 23.3 | 23.3 | 37.0 | 27.3 | 21.3 | 74.0 | 31.0 | 28.0 |

The column-to-subtask mapping is from the header order (Rel.Dist, Rel.Size | Rel.Posi, Abs.Dist, Spatial Scale | Room-to-Room, Route Plan | Same Dim, Diff Dim, Diff Angle, Sem-to-Scene, Draw-to-Scene | Func.Spec, Group-by-Use, Optim.Use, Comp.Comple, Topo.Depth). **[READ, mapping checked against 17 values per row]**

Observations **[INFERRED from Table 1]**:
- Absolute distance, a measuring task, is *not* the weakest model subtask. GPT-5.2 scores 51.5 on it against 44.8 on relative distance, and it is the weakest *human* subtask (69/68).
- Topological depth (counting rooms along a path) is the widest model–human gap: GPT-5.2 24.0 (below chance) against humans 93.0.
- Knowledge-like "Functional Speculation" is near ceiling for frontier models (90–98).

Error taxonomy (App. D) [READ]: "Relational Reasoning Error ... failures in correctly establishing or computing quantitative or qualitative relationships among spatial entities, such as distance, relative size, topological connectivity, or path length. Such errors typically occur during multi-step accumulation, comparison, or spatial inference processes". Figure G13 caption: "GPT-5.2 appropriately leveraged doorway dimensions as a reference scale, but introduced errors when applying this reference to precise distance counting and aggregation".

---

## 8. TakeoffBench-v1 (inside "Handoff-H1") — arXiv 2608.15032

Source read: https://arxiv.org/html/2608.15032 (full HTML). Title on arXiv: "Handoff-H1: An Orchestrated Vision-Agent System for Material Quantity Takeoff from Construction Blueprints". TakeoffBench-v1 is the benchmark defined in its §4. **Vendor paper** (Handoff builds the winning system); the data is available on request only, and scoring is by an LLM judge (gpt-5.5) averaged over 10 judge runs. 10 residential sets, 1,348 primary items scored.

Metrics [READ]: "Coverage is the share of ground-truth primary items for which the model produced a matching prediction; it measures completeness." "Quantity Precision@25% (P@.25) is the share of matched items whose predicted quantity falls within 25% of the approved quantity." Composite = coverage^0.4 · precision^0.6. The baselines are tool-using agents: "Each baseline model runs as an agent that must emit a structured set of line items per trade ... a visual-analysis tool (backed by Gemini 3.1 Pro) that answers targeted visual questions about a region on demand" (§4.4).

### Table 1 [READ]

Caption: "Table 1: Main comparison on TakeoffBench-v1 (all 10 sets). Every system works from the raw blueprint PDF; baselines additionally receive the visual-analysis equalizer where needed, and their scores are averaged over repeated runs."

| System | Composite | Coverage (recall of items) | P@.25 (quantity within 25%) |
|---|---|---|---|
| Handoff-H1 | 81.6 | 86.1 | 78.8 |
| Human estimators | 77.6 | 65.5 | 87.9 |
| claude-fable-5 | 61.4 | 77.3 | 52.8 |
| gpt-5.6 | 58.6 | 72.3 | 51.3 |
| claude-opus-4-8 | 54.6 | 67.4 | 48.0 |
| Kimi-K2.6 | 54.5 | 64.6 | 50.2 |
| claude-sonnet-4-6 | 53.9 | 72.2 | 44.7 |
| GLM-5.2 | 41.6 | 46.7 | 40.0 |
| DeepSeek-V4-Pro | 34.7 | 26.7 | 44.7 |

> "coverage exceeds precision for every one of the seven models—claude-fable-5 finds 77.3% of the primary items but quantifies only 52.8% of its matches within the 25% band. The bottleneck for a capable general agent is no longer locating the scope of a takeoff; it is the dimensional reasoning that turns a found item into a defensible quantity. The human estimators fail in exactly the opposite direction (65.5 coverage, 87.9 precision)" (§5.1)

Extra items (false positives) are not reported. Coverage is recall only. **[READ: metric definitions contain no precision-over-predictions term]**

### Table 2, per trade, counting vs measuring [READ]

Caption: "Table 2: Per-trade composite score on TakeoffBench-v1, pooled over all 10 sets (baselines also over repeated runs)."

| Trade | H1 | Estimators | fable-5 | gpt-5.6 | opus-4-8 | sonnet-4-6 |
|---|---|---|---|---|---|---|
| Plumbing (fixtures, count) | 94 | 89 | 90 | 89 | 89 | 82 |
| Windows & Doors (count) | 88 | 89 | 69 | 66 | 68 | 66 |
| Electrical | 81 | 85 | 70 | 69 | 68 | 72 |
| Framing (linear) | 82 | 71 | 54 | 49 | 38 | 39 |
| Drywall (area) | 85 | 61 | 52 | 54 | 56 | 45 |
| Siding (area) | 65 | 82 | 51 | 48 | 42 | 49 |
| Concrete (volume) | 72 | 72 | 54 | 51 | 45 | 46 |

> "counting-like trades are where everyone converges: Plumbing is the best or near-best trade for every system in the table—fixtures are enumerable" (§5.3)

> "Trades measured in linear or square feet (framing, siding, roofing) show consistently higher error rates than discrete-count trades (doors, windows, fixtures), in Handoff-H1 and in every baseline (Table 2)." (§6)

The authors also note that the metric is biased *against* counts: "This simplifies comparison across runs, at the cost of overpenalizing counts: an off-by-one error typically exceeds the 25% tolerance" (§4.3).

Bearing on the explanations **[INFERRED]**: with tools, counts of discrete items are the *easy* trades and continuous measurement plus derivation is the hard core. The frontier agents' deficit is quantity precision, not recall.

---

## 9. IFC-Bench (Hellin) — dataset card + the "hellin2026" paper, arXiv 2605.01698

Sources read:
- HF dataset card https://huggingface.co/datasets/sylvainHellin/ifc-bench/raw/main/README.md (v2.0.3).
- GitHub README https://raw.githubusercontent.com/sylvainHellin/ifc-bench/HEAD/README.md (v1, archived; it states it is superseded by the HF v2).
- Paper https://arxiv.org/html/2605.01698 (full HTML). The arXiv title is "BIM Information Extraction Through LLM-based Adaptive Exploration". The HF card cites it as Hellin, Jang, Fuchs, Nousias, Borrmann, "Agentic Search for BIM Information Extraction: Systematic Evaluation", *Automation in Construction* 192, 107260 (2026), and says "The preprint version is available on arXiv as 2605.01698". The card's split file is named `eval-split-hellin2026.csv`, so this is the "hellin2026" paper.
- **Not read:** the companion paper cited on the card, "Hellin, S., Nousias, S., & Borrmann, A. (2026). Evaluating AI Systems for BIM Information Retrieval: A Multi-Dimensional Framework Beyond Binary Accuracy. GNI 2026." An arXiv author search found no preprint, so I report nothing from it.

### Categories (HF card, verbatim) [READ]

| Category | Name | Count (v2, all 1,027) | Description |
|---|---|---|---|
| 1 | Direct Information Retrieval | 152 | "Answerable through direct access to explicitly stored BIM element properties, without requiring computation." |
| 2 | Computational Aggregation | 569 | "Require simple, unambiguous mathematical operations (counting, summation, averaging, filtering) on directly accessible data." |
| 3 | Geometric/Spatial Computation | 112 | "Require complex computations involving geometric properties, spatial relationships, or derived measurements not directly stored." |
| 4 | Incomplete Information | 194 | "The required information is not fully available in the BIM model; answering requires assumptions or acknowledging limitations." |

### Do the models use tools or code? Yes, in every condition [READ]

All 12 cells write Python against IfcOpenShell. "Static" means one code block executed once; "Adaptive" means an iterative code-execution loop. There is **no no-code / pure-LLM condition**.

> "In a zero-shot configuration, the same LLM receives the question, model path, and any available tools or documentation, then generates a single code block. This code is executed once; the LLM receives the combined stdout and stderr and produces a final answer or abstains." (§4.2)

> "All experiments use GLM backbone models ... GLM 4.7 ... GLM 4.5 Air ... Both models access IFC files through IfcOpenShell [52], with code execution occurring in persistent, sandboxed Python environments" (§4.4)

Metric: an answer is correct only if four LLM-judged criteria (faithfulness, completeness, transparency, relevance) all pass. Abstentions count as wrong (§4.3.2).

### Table 4, per category [READ]

Caption: "Table 4: Per-category accuracy (correct rate, %) across the 3 × 4 ablation matrix. Bold indicates the highest accuracy per category. Category 3 has n<60 per cell; results should be interpreted with caution."

| Category (test n) | Configuration | None | Doc | Manual tools | Auto tools |
|---|---|---|---|---|---|
| 1 Direct (72) | Adaptive GLM-4.7 | 55.6 | 63.9 | 59.7 | 58.3 |
| | Adaptive GLM-4.5 Air | 31.9 | 27.4 | 23.3 | 21.6 |
| | Static GLM-4.7 | 23.9 | † | 20.0 | 12.5 |
| 2 Aggregation (283) | Adaptive GLM-4.7 | 53.4 | 51.6 | 49.8 | 50.5 |
| | Adaptive GLM-4.5 Air | 20.4 | 27.1 | 13.0 | 21.6 |
| | Static GLM-4.7 | 15.2 | † | 14.2 | 13.6 |
| 3 Geometry (57) | Adaptive GLM-4.7 | 66.7 | 68.4 | 66.7 | 66.7 |
| | Adaptive GLM-4.5 Air | 36.8 | 42.1 | 24.6 | 27.6 |
| | Static GLM-4.7 | 5.3 | † | 3.8 | 3.5 |
| 4 Missing info (102) | Adaptive GLM-4.7 | 57.8 | 58.8 | 61.8 | 60.8 |
| | Adaptive GLM-4.5 Air | 29.4 | 36.3 | 11.7 | 29.0 |
| | Static GLM-4.7 | 34.3 | † | 35.7 | 36.3 |

Discrepancy: the paper gives test counts "Category 1 = 72, Category 2 = 283, Category 3 = 57, and Category 4 = 102" (§4.4), while the HF card's fixed split says "Per category (1/2/3/4): 72 / 289 / 50 / 103". **[READ both; not reconciled]**

### Table 3, overall [READ]

Caption: "Table 3: Accuracy across the 3 × 4 ablation matrix with bootstrap 95% confidence intervals." No augmentation: Adaptive-4.7 56.0% [51.8, 60.3]; Adaptive-4.5 Air 25.7%; Static-4.7 19.1% [15.8, 22.5]. Abstention: Adaptive-4.7 5.8–6.8%; Static-4.7 43.0–55.1%.

### Why "direct lookup" scored below "geometry" [READ]

> "A notable finding is that Category 3 accuracy (66.7%) exceeds Category 1 (55.6%) for the adaptive configuration, inverting the expected ordering where direct property retrieval should be easier than computation. This inversion has three root causes: materials-related questions (26% of Category 1) achieve only 42% accuracy due to deeply nested IFC material structures that the agent systematically under-explores; Category 1 frequently requires exhaustive element lists where any omission triggers failure, while Category 3 answers are predominantly single computed values; and the adaptive paradigm disproportionately helps computation (+61.4pp over static) versus retrieval (+31.6pp). Under the static paradigm, the expected ordering holds (Cat 1: 23.9% > Cat 3: 5.3%)." (§5.1.2)

> "the static configuration abstains on over 75% of these questions, effectively refusing computation tasks when no pre-computed property is available" (§5.1.2); "static approaches abstain 75.4% of the time" on Category 3 (§6.1)

> "The “Direct Property” label masks a spectrum from trivial single-value lookups to exhaustive multi-element material decompositions." (§6.1)

Bearing on the explanations **[INFERRED]**:
- With iterative code, aggregation (53.4) is about level with direct lookup (55.6), and geometry is highest (66.7).
- The hard factor the authors name is *exhaustive listing / traversal of nested structure* ("any omission triggers failure"), not arithmetic.
- In single-pass code, geometry collapses to 5% mostly through abstention. That is an iteration/feedback effect, not a counting effect.
- Note the domain: IFC is structured data, not a drawing image, so perception is not involved at all here.

---

## 10. BlueprintSymVL — Results in Engineering 28 (2025) 108171

Sources read:
- Full text, publisher version of record, from the Chalmers repository: https://research.chalmers.se/publication/549362/file/549362_Fulltext.pdf. The cover sheet reads "Citation for the original published paper (version of record): Shteriyanov, V., Dzhusupova, R., Bosch, J. et al (2025) ... Results in Engineering, 28." Tables read from rendered PDF pages 8–9.
- Zenodo record 17250377 (metadata via API): "`Regular/`: 100 clean blueprint regions for the primary evaluation. `Noisy/`: 100 occluded versions of the regions in `Regular/`".
- ScienceDirect returned 403 to a plain fetch, so the Chalmers copy was used.

Set-up [READ]: P&ID regions of 860×860 px; 5 symbol classes; one-shot visual example in context; the model must return count plus labels. "5 classes × 4 scenarios × 5 regions" = 100 regions, i.e. 25 regions per scenario. No tools.

Scenario definitions [READ]:
- "Baseline: A region containing the target symbol with few or no other symbols present. No similar symbols to the target are present."
- "Dense Region: We define a region as dense if it contains at least 10 symbols, based on our industrial experience, given its 860x860 size."
- "Similar Symbols: A region containing 2 or 3 symbols in total, including the target and at least one visually similar distractor."
- "Negative Case: A region that does not contain the target symbol, used to evaluate the model’s ability to avoid false positives."

Metric [READ]: "Exact Match Rate (EMR): ... A response is considered correct if the VLM reports both the correct final count and a complete set of labels that all meet the 85% fuzzy matching threshold against the ground truth."

### Table 3 [READ]

Caption: "Table 3: Performance on Baseline Regions, Dense Regions, Regions with similar symbols." (EMR / Recall / Precision, %)

| Scenario | GPT-4o EMR/R/P | Gemini 2.5 Pro EMR/R/P | InternVL 2.5 78B EMR/R/P | Qwen 2.5 VL 72B EMR/R/P |
|---|---|---|---|---|
| Baseline | 72 / 86 / 71.67 | 86 / 88 / 91.67 | 16 / 42 / 25.61 | 86 / 90 / 90 |
| Dense Regions | 26 / 51.14 / 41.67 | 32 / 65.91 / 60.42 | 2 / 15.91 / 12.84 | 10 / 55.68 / 35.77 |
| Similar Symbols | 18 / 61.11 / 36.67 | 38 / 75.93 / 53.25 | 0 / 40.74 / 24.44 | 28 / 79.63 / 47.78 |

### Table 4, none-present (Negative Case), false-positive counts [READ]

Caption: "Table 4: Performance on Regions without target symbols (Negative Case)." FP: GPT-4o 64; Gemini 2.5 Pro 48; InternVL 2.5 78B 91; Qwen 2.5 VL 72B 38. These are counts over 25 negative regions; no EMR is printed for this scenario. **[READ; the 25 is INFERRED from 5 classes × 5 regions]**

### Table 6, clean vs occluded [READ]

Caption: "Table 6: Robustness to Occlusions Results." (EMR / R / P)

| | GPT-4o | Gemini 2.5 Pro | InternVL 2.5 78B | Qwen 2.5 VL 72B |
|---|---|---|---|---|
| Regular | 36 / 67.71 / 42.48 | 63 / 77.08 / 58.73 | 6 / 29.17 / 15.22 | 43 / 76.04 / 46.5 |
| Occluded | 24 / 58.33 / 33.14 | 38 / 71.88 / 48.25 | 3 / 30.21 / 15.43 | 38 / 66.67 / 40.51 |

Overall (Table 2, "Overall Results.") EMR: GPT-4o 30; Gemini 2.5 Pro 50.5; InternVL 4.5; Qwen 40.5.

> "three top-performing models, their average Exact Match Rate (EMR) from a high of 81.3% in simple baseline scenarios plummeted to just 22.7% in dense regions and to 28.0% when facing visually similar distractors ... From an average of 84.4% in the baseline, precision fell to 46.0% in dense regions and 45.9% when faced with similar symbols." (§5 Discussion)

> "A critical pattern observed across all models is the large disparity between Recall and Precision. For instance, Qwen 2.5 VL 72B’s 71.35% Recall is paired with a much lower 43.49% Precision. This indicates a general tendency for current VLMs to produce a high number of false positives" (§4.1)

Bearing on the explanations **[INFERRED]**:
- The same count-and-label task falls from 86% to 10–32% EMR when the region holds 10 or more symbols. That is a density/perception effect at a fixed crop size.
- "Similar Symbols" regions hold only 2–3 symbols, yet EMR falls to 18–38%. A small count with a look-alike is about as hard as a dense region, so count size alone does not explain the drop.
- The failure is mainly **extra items**: recall stays above precision in every scenario.

---

## 11. PIDQA (Gupta, Wei, Czerniawski, Eiris) — MAKE 7(2):39, 2025

Source read: the publisher PDF from MDPI's own file host, https://mdpi-res.com/d_attachment/make/make-07-00039/article_deploy/make-07-00039.pdf (10 pages, header "Mach. Learn. Knowl. Extr. 2025, 7, 39"). The www.mdpi.com article page returned 403 to both curl and WebFetch. Also read: GitHub README https://raw.githubusercontent.com/mgupta70/PIDQA/HEAD/README.md.

**What is evaluated.** No VLM answers from the image. The pipeline is: YOLOv11 symbols + KerasOCR text + line detection → a labelled property graph → gpt-3.5-turbo writes a Cypher query → the query is executed. So **every counting answer is computed by a tool (a graph database)**; the LLM only translates the question.

> "Step 1: User inputs a query; Step 2: LLM transforms the user query into a Graph Query Language (GQL); Step 3: the query is executed on LPG, and the response is received" (Figure 7 caption)

Perception stage, Table 3 "Results of entity recognition." [READ]: Symbols (YOLOv11) R 0.999 / P 0.997 / F1 0.998; Text (KerasOCR) F1 0.994; Lines F1 0.997.

### Table 4 "Results of information retrieval." (gpt-3.5, accuracy by context level) [READ]

| Task | Level 0 (no schema) | Level 1 (basic schema) | Level 2 (enhanced schema) | Level 3 (+ few-shot) |
|---|---|---|---|---|
| Simple counting | 0.127 | 0.866 | 0.871 | 0.995 |
| Spatial counting | 0.571 | 0.713 | 0.88 | 0.986 |
| Spatial connections | 0.135 | 0.29 | 0.54 | 0.975 |
| Value | 0.172 | 0.565 | 0.762 | 0.97 |

> "Level 0 context: ... Success occurred only in cases where the user query directly mapped to the schema elements. Failures arose from minor paraphrasing (e.g., “classified under” vs. “in class”)" (§4.3)

> "statistical priors alone could not resolve alignment in compositionally complex queries and inherent randomness in the LLM, leading to incorrect generation ranging from 12% in spatial counting to 46 % in spatial connections." (§4.3, Level 2)

**No breakdown by count size** is reported (searched the full text). The size of the evaluation question set for Table 4 is not stated in the passages I read. **[READ: absence]**

Bearing on the explanations **[INFERRED]**: once detection is near-perfect (F1 0.998) and the count is executed by a database, counting reaches 0.995. The remaining error is *entity/definition mapping*, i.e. which schema field "class 27" refers to. Paraphrase sensitivity at Level 0 is the ambiguity explanation in its purest form.

---

## 12. Circuit-VQA (Mehta, Singh, Varma, Gupta) — ECML PKDD 2024, LNCS, DOI 10.1007/978-3-031-70341-6_26

**COULD NOT READ THE FULL TEXT. No numbers are reported from it.**
- Springer chapter page https://link.springer.com/chapter/10.1007/978-3-031-70341-6_26: abstract and references only, full text behind "Access this chapter / Buy Now".
- No arXiv preprint was found (arXiv API title/all-field searches for "Circuit-VQA").
- GitHub README (https://github.com/rahcode7/Circuit-VQA, via GitHub API): dataset-preparation and training scripts only, no results. It names the question families "count based", "spatial count based", "junction based", "position based", "value based".
- The first author's IIIT Hyderabad master's thesis surfaced in search, but its CDN link returned 404 and the publication page did not connect.

---

# Part B — General (non-AEC) evidence

## 13. "Vision language models are blind" (Rahmanzadehgervi et al.) — arXiv 2407.06581

Source read: https://arxiv.org/html/2407.06581 (full HTML, latest version).

Counting against number of objects [READ]:

> "On counting overlapping circles, pentagons, and nested squares, VLM mean accuracy is 39.44%, 30.99%, and 74.99%, respectively (Tab. 1d–f)." (§4.4)

> "All four models are at least 83% accurate in counting 5 circles. Yet, surprisingly, increasing the number of circles by only one causes accuracy to dip substantially to near zero for all models, except Sonnet-3.5 (Fig. 5; column 6–9)." (§4.4)

> "When there are more than 5 circles ... Gemini-1.5 predicts “5” 99.74% of the time regardless of the actual number of circles (Tab. T13) ... VLMs are biased towards the well-known 5-circle Olympic logo" (§4.4). This is a training-prior effect, relevant to the contamination/prior explanation.

Text presence changes counting (modality) [READ]:

> "after adding a single word to each cell, we observe the accuracy of all VLMs to almost double (e.g., from 26.13% to 53.03% for GPT-4o) (Tab. T15). Yet, no models can solve this task with the best model (Sonnet-3.5) performing at 88.68% on text-containing grids and 59.84% on empty grids" (§4.5)

Path counting falls with the number of paths [READ]: "Sonnet-3.5 from 93.33% to 58.33% and 22.91% as the complexity of the maps increases from 1, 2 to 3 paths" (§4.6).

Resolution is not the driver here [READ]: appendix headings "0.F.2 Finding: image resolution does not affect VLMs performance" and "0.J.2 Finding: different resolutions have no impact on most VLMs’ performance"; Fig. F5 caption: "There is no correlation between the resolution of the image (left) and VLMs’ performance."

## 14. Molmo / PixMo (Deitke et al.) — arXiv 2409.17146

Source read: https://arxiv.org/html/2409.17146.

Table 1 (academic benchmarks), PixMo-Count test column [READ]: GPT-4V 45.0; GPT-4o-0513 59.6; Gemini 1.5 Pro 64.3; Claude-3.5 Sonnet 58.3; Molmo-72B 85.2. CountBenchQA column: GPT-4o 87.9; Claude-3.5 Sonnet 89.7; Molmo-72B 91.2. PixMo-Count is described as "a new counting benchmark, PixMo-Count, which features more challenging natural images than CountBenchQA" (Table 1 caption), with "120 samples per count from 2 to 10" in its validation and test sets (§3).

Explicit enumeration helps counting [READ]. Caption: "Table 4: Counting ablations ... CBQA is the CountBenchQA test set and PCQA is the PixMo-Count validation set." Strategy (CBQA / PCQA): "count" 87.9 / 80.2; "point then count" 89.4 / 86.3; "count then point" 81.5 / 77.6; "pointing + regex" 88.4 / 85.4. Points: "actual, correct" 89.4 / 86.3 vs "random, correct" 85.9 / 76.3.

> "Chain-of-thought point-then-count performs significantly better than generating a count only or generating a count followed by points." (§6)

## 15. Oolong (Bertsch et al.) — arXiv 2511.02817

Source read: https://arxiv.org/html/2511.02817. A long-context *aggregation* benchmark (classification + counting / filtering / temporal over many items).

Appendix Table 3 (scores averaged 8K–128K for synth) [READ]. Header "| Model | Avg. | 8K | 16K | 32K | 64K | 128K | Avg. | 55K | 118K | 175K |". Gemini-3-Pro synth 78.69 avg (8K 90.94 → 128K 62.42); GPT-5 70.75 (85.56 → 46.36); Claude-Sonnet-4 58.18 (74.43 → 48.02); o3 62.37 (86.80 → 37.45).

The bottleneck is aggregation, not per-item classification [READ]:

> "To isolate the effects of aggregation and classification, we consider simpler settings for both dataset splits. In both settings, we see that aggregation is the bottleneck: scores are only marginally improved by removing the classification task." (§4.4)

> "adding labels improves accuracy; however, this improvement ranges from 10.9 points to only 0.79 points." (§4.4, Fig. 4)

A retrieval + code tool did *not* help [READ]:

> "a simple iterative RAG baseline ... equipped with tool calls for retrieval (at an utterance level, using a BM25 retriever) and code execution ... This system substantially underperforms directly using GPT-5 (with one transcript: -16.15 points; with two transcripts: -17.67 points)." (§4.5)

Refusal and abstention confound accuracy [READ]: "at 256K, GPT-5 attempts 83% of queries and answers 44.5% of these correctly, while GPT-5.2 attempts only 32% with an accuracy of 52.8%." (§4.3)

## 16. NoLiMa (Modarressi et al.) — arXiv 2502.05167

Source read: https://arxiv.org/html/2502.05167. Single-fact *retrieval* where question and needle share no literal words.

Table 3 [READ], caption "NoLiMa benchmark results on the selected models ...": GPT-4o base 99.3; 1K 98.1; 4K 95.7; 8K 89.2; 16K 81.6; 32K 69.7. Llama 3.3 70B base 97.3 → 32K 42.7. Gemini 1.5 Pro 92.6 → 32K 48.2.

> "At 32K, for instance, 11 models drop below 50% of their strong short-length baselines." (Abstract)

Literal match is the variable [READ]. Caption: "Table 6: Results in two literal match setups: direct and multiple choice (MC) questions. Model: Llama 3.3 70B." At 8K / 16K / 32K: Direct 98.3 / 98.5 / 98.5; One-hop 84.1 / 73.2 / 56.2; One-hop w/ Literal Match (MC) 98.7 / 97.4 / 93.1; Two-hop 57.4 / 42.7 / 25.9.

Bearing **[INFERRED]**: "lookup" is easy only when the question's words appear in the source. A lookup needing a latent link (e.g. a symbol to its legend meaning) degrades with length like aggregation does.

## 17. Faith and Fate (Dziri et al.) — arXiv 2305.18654

Source read: https://arxiv.org/html/2305.18654.

> "off-the-shelf ChatGPT and GPT4 achieve only 55% and 59% accuracies on this task, respectively" (§1, on 3-digit × 3-digit multiplication)

> Figure 2 caption: "(a) Zero-shot accuracy. Axes refer to problem sizes (number of digits in multiplication, number of houses and attributes in puzzle, and sequence length in the DP task). Transformers’ accuracy decreases to near zero as task complexity increases, measuring task complexity by the problem size."

> "82.3% of the final correct answers for 4-digit by 2-digit multiplications (a setting unseen during training) had at least one error in the computation graph, but still produced correct answers." (§3, memorization / pattern-matching evidence)

The per-cell values of Fig. 2 are in a heat-map image, so I give no per-digit numbers.

## 18. V* / SEAL (Wu & Xie) — arXiv 2312.14135

Source read: https://arxiv.org/html/2312.14135. V*Bench: "191 high-resolution images from SA-1B dataset [19] with an average image resolution of 2246 × 1582" (§4).

Table 1 [READ], caption "Evaluation of multimodal systems on V∗Bench ...". Attribute / Spatial / Overall: GPT-4V 51.30 / 60.52 / 54.97; Gemini Pro 40.86 / 59.21 / 48.16; LLaVA-1.5 43.47 / 56.57 / 48.68; SEAL (with visual search) 74.78 / 76.31 / 75.39; Human 98.26 / 100.00 / 98.95; Random Guess 26.73 / 50.00 / 35.99.

## 19. ZoomEye (Shen et al.) — arXiv 2411.16044

Source read: https://arxiv.org/html/2411.16044.

Table 2 [READ], caption "Results of different models on high-resolution benchmarks. FSP: Fine-grained Single-instance Perception; FCP: Finegrained Cross-instance Perception."
- LLaVA-ov-7B, V*Bench overall: 75.39 → 90.58 with Zoom Eye (+14.19).
- HR-Bench 4K FSP: 72.0 → 84.25 (+12.25); FCP: 54.0 → 55.0 (+1.0).
- HR-Bench 8K FSP: 67.25 → 88.5 (+21.25); FCP: 52.25 → 50.0 (−2.25).
- InternVL2.5-8B HR-8K FSP: +28.25; FCP: +4.25.

Counting barely moves (Appendix C, Table 9, MME-RealWorld, LLaVA-ov-7B) [READ]: Vehicle counting 59.89 → 61.14 (+1.25); Person counting 61.35 → 61.87 (+0.52); Person color 24.72 → 44.94 (+20.22). In Table 3, RS/Count: 32.95 → 35.56 (+2.61).

> Table 4 caption: "Comparison of MLLM performance conditioned on whether zoom is successful. A zoom is considered successful when the searched box covers at least 50% of the target object." Zoom succeeded: 93.45; zoom failed: 54.55 (LLaVA-ov-7B, V*Bench).

Bearing **[INFERRED]**: zoom/crop tools fix *single small-object* perception (+12 to +28) and leave *cross-instance* questions and counting nearly flat (−2 to +4). This separates the resolution explanation from the aggregation explanation within one paper.

---

# Access log

Full text read: AEC-Bench (2603.29199), AECV-Bench (2601.04819, PDF plus released CSVs), DrawingVQA (2607.15418), AECBench (2509.18776), CEQuest (2508.16081), MechVQA (2605.30794), ArchSIBench (2605.20837), Handoff-H1 / TakeoffBench-v1 (2608.15032), IFC-Bench v2 paper (2605.01698) plus HF card, BlueprintSymVL (Chalmers repository copy of the published version), PIDQA (MDPI PDF host), VLMs-are-blind, Molmo, Oolong, NoLiMa, Faith and Fate, V*, ZoomEye.

Could not read (nothing reported from them):
- **Circuit-VQA** (ECML PKDD 2024): Springer paywall; no preprint found; the GitHub README has no results.
- **IFC-Bench companion paper** "Evaluating AI Systems for BIM Information Retrieval: A Multi-Dimensional Framework Beyond Binary Accuracy" (GNI 2026): not found online.
- Michelangelo (2409.12640) was fetched but not read for lack of room; nothing from it is reported.

Values marked [CHART] (AECV-Bench Fig 6) are read off a bar chart. Values marked [COMPUTED] (AECV-Bench count-size buckets, AECBench level means) are mine, from the authors' released files or printed tables.

# Cross-paper notes [INFERRED throughout]

1. **Counting is not uniformly the weak category.**
   - It is the weakest in AECV-Bench QA (most models), DrawingVQA QTO and BlueprintSymVL.
   - It is mid-pack in MechVQA (IC 62–88; Item Localization and Projection are worse).
   - With tools it is the *easiest* trade in TakeoffBench (Plumbing 82–94, Windows & Doors 66–89), and 0.995 in PIDQA once a detector plus a database does the counting.
2. **Count size and "text anchoring" are confounded in AECV-Bench.** The easy classes (bedroom, toilet) are also the low-count classes. Door/window exact-match falls monotonically with ground-truth count (Gemini doors 0.80 at 0–2 → 0.11 at 15+), and misses dominate at high counts.
3. **Density versus look-alikes (BlueprintSymVL).** Density (10 or more symbols) and look-alikes (only 2–3 symbols) cut EMR about equally (86 → 10–38). The look-alike case is a perception/discrimination failure at small counts. Here the errors are mostly *extra* items (recall above precision).
4. **Missed vs extra items differ by setting.**
   - Extras dominate in BlueprintSymVL (P < R) and in AEC-Bench submittal review ("over-generate findings").
   - Misses dominate in high-count AECV-Bench plans.
   - TakeoffBench reports recall (coverage 67–77%) above quantity precision (45–53%) for frontier agents and does not measure extras at all.
5. **Tools change modality more than they fix aggregation.**
   - Parse/text tools help retrieval tasks (AEC-Bench +18 to +32) and not geometry-grounded ones (−0.5 to −3.6).
   - Vector-PDF input helps GPT models by +5.4 and hurts Gemini by −5.4 to −15.2 (DrawingVQA).
   - Converting code-tables to text lifts table questions from about 40–45% to 87–99% (AECBench).
   - Zoom fixes single-object perception (+12 to +28) but not counting (+0.5 to +2.6) (ZoomEye).
   - RAG plus code *lowered* Oolong aggregation by 16–18 points.
6. **Resolution matters less than expected.** In DrawingVQA, a 25× pixel cut costs about 5 points on average. VLMs-are-blind finds no resolution effect on its counting tasks.
7. **Exhaustive listing is the shared hard core under structured access.** IFC-Bench reports direct lookup (55.6) below geometry (66.7) because "Category 1 frequently requires exhaustive element lists where any omission triggers failure". AECBench's list-every task over a table scores about 30, against about 70 over text.
