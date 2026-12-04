# Checks on the benchmark results (2026-10-30)

Every number below was recomputed before use, by two independent routes:
- check scripts written separately from the scripts that made the results (`scripts/check_region_stability.py`
  is in this repo; the one-off recount script is not, because it pinned file counts that were later corrected);
- a second pass that wrote its own code from the raw files, without running or reading the scripts here. That
  code is not in this repo.

## Safe to quote as is

| Result | Checked value |
|---|---|
| 11 benchmarks, questions per file, total | 16,965 (every file matches) |
| English questions in the 6 drawing benchmarks; "symbol" / "legend" in the question text | 5,386; 10; 5 (question text only: the AECV counting instruction mentions symbols in all 120 rows) |
| AECBench distinct questions / repeats / repeats in code-clause interpretation (task 2-1) | 4,695 / 2,546 / 1,638 |
| CEQuest multiple-choice answers pointing to an option that is not stored | 30 of 101; every question stores only 3 options, in the source file too |
| MechVQA repeats (same image, same question) | 9, of which 6 have differently written answers |
| DrawingVQA `<image_name>` placeholder | 91 of 92 |
| AECV floor-plan doors | median 9, max 34 |
| Answer types | 62% auto-gradable, 24% free text |
| AECV repo baselines (exact count over 120 plans) | best mean gemini_35_flash 0.543; best door 0.43, window 0.39 (both gemini_35_flash), space 0.27 (qwen), bedroom 0.93, toilet 0.84; QA best claude_fable_5 0.901; cost $9.22 counting, $7.51 QA |
| AEC-Bench paper, Table 2 | note-callout best 42.9; submittal best 23.1; spec-drawing best 71.8; cross-reference-resolution GPT-5.4 84.3; sheet-index 97.6; navigation 100 with tools; pdftotext in 77% of runs; pdftoppm 96% Codex / 32% Claude |
| Which questions get a picture | 4,818 pictures + 196 PDF drawing sets; 1,026 IFC; 1,222 rules PDF; 9,703 text only |
| Jev run | 5,014 questions, one answer each, all jev-1.14.0, 11.4 M tokens, $0.48 |
| Jev repeatability (100 questions asked twice) | same category 97/100; 9 of 1,200 yes/no answers flipped; largest probability change 0.11 |

## Quote only with this wording

- **AECBench conflicting keys:** 5 groups of identical questions carry different keys, but only 3 are
  multiple-choice; 2 are free-text tasks. Example: the timber-truss camber question with identical
  options appears 4 times under two instruction wordings, keyed A, A, B, B.
- **AECV OCR boxes:** none of the 46 box fields is usable (45 are the literal template `<x1>…`, 1 is a
  dummy `100,100,200,200`), not "45 of 46".
- **AEC-Bench visual callouts:** the mean reward is about 5 on the 10 callout cases that need visual
  inspection. Not "found 5% of the time".
- **AECV-Bench paper, door and window counting:** the abstract says "often 0.40–0.55", but that is the
  mean over all counted classes. Its own Table 1 has doors at most 0.39 and windows at most 0.34 (Gemini
  3 Pro). The repo's newer runs: doors 0.43, windows 0.39.

## Corrected

| Was | Now | Why |
|---|---|---|
| 78% of 4,430 drawing questions need only the drawn view | **54% of 1,905** drawing questions outside ArchSIBench | Looked at one ArchSIBench image per task: at least 5 of its 17 tasks show photos or 3D renders, which Jev (text only) called drawings. ArchSIBench pictures are plan crops, 3D views or photos, never full sheets, so "which region" does not apply to it. |
| Legend needed by "about 30" questions | 22 | miscount |
| Whole-sheet layout flagged on 694 | 689 | miscount |
| count_find AECV 150, DrawingVQA 22 | 145, 9 | the first build kept counts of sheet parts and annotation (views, notes, tables, tags, levels, lines) |
| PIDQA ids | now unique | spatial counting asks 1,065 (sheet, class pair) twice in different words; same answer every time |

Region table after the correction (drawing questions, ArchSIBench left out):

| | Drawing only | One block only | Drawing + block | 2+ blocks | Other sheets / documents | Unclear |
|---|---:|---:|---:|---:|---:|---:|
| AECV-Bench (312) | 244 | 37 | 12 | 11 | 0 | 8 |
| DrawingVQA (92) | 37 | 14 | 24 | 5 | 9 | 3 |
| MechVQA (1,185) | 728 | 294 | 115 | 20 | 7 | 21 |
| AEC-Bench (196) | 15 | 8 | 29 | 3 | 141 | 0 |
| DesignQA (120) | 0 | 0 | 0 | 0 | 120 | 0 |
| **All (1,905)** | **1,024 (54%)** | **353 (19%)** | **180 (9%)** | **39 (2%)** | **277 (15%)** | **32 (2%)** |

AECV's 120 floor plans are plan-only images, so "drawing only" holds for them by construction.

## Limits that stay

- Jev judged regions from text only and never saw a picture.
- Hand check: 41 drawing questions, same region set as Jev on 28. One of them (DrawingVQA 005) was not
  blind, because its pilot answer had been seen first. Jev tends to add a block (sheet index,
  abbreviations), and "whole-sheet layout" is over-called, so it is left out of the table.
- 850 MechVQA questions are in Chinese, where Jev is weaker.
- The AECV baseline CSVs were read from the one download and not re-fetched from GitHub.
