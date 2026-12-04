# The common question layout

Every benchmark is converted to one JSONL file, `questions/<benchmark>.jsonl`, one question per line, with the
same ten fields. The machine-readable form is [`schema/question.schema.json`](schema/question.schema.json);
[`examples/sample_questions.jsonl`](examples/sample_questions.jsonl) holds three made-up rows.

| Field | Type | What it holds |
|---|---|---|
| `benchmark` | text | The benchmark's name. The same on every line of a file. |
| `id` | text | The question's id inside its benchmark, unique within the file. Taken from the benchmark where it has ids; otherwise built from the task and the row number. |
| `task` | text | The benchmark's own task family. |
| `question` | text | The text the model is asked, as the benchmark wrote it. Nothing is translated or edited. |
| `instruction` | text or null | The benchmark's own prompt around the question, if it has one (AECBench's one-shot prompt, AECV-Bench's counting rules). |
| `options` | list or null | Multiple-choice options when the benchmark stores them apart from the question. Plain text, or `{label, type, content}` where an option is itself an image (ArchSIBench). AECBench keeps its A-D options inside the question text. |
| `answer` | anything | The reference answer exactly as the benchmark stores it: text, a letter, a number, a JSON object, code. Null when the benchmark has no key (LLM-BEM-Engineer). |
| `inputs` | list of text | Links to the files the question needs: a drawing image, a PDF set, an IFC model. Links only. The files are not downloaded. |
| `language` | text | `en` or `zh`. |
| `meta` | object | Everything else the source row carries: level, difficulty, split, image ids, and so on. |

The files in `count_find/` (made by `scripts/count_find.py`) keep these fields and add four:

| Field | Type | What it holds |
|---|---|---|
| `ask` | text | `count`, `count with a condition`, or `find`. |
| `asset` | text | What is counted or found, as the benchmark names it. |
| `exemplar` | object or null | The picture of the symbol the model is shown, if any: an example crop or a symbol sheet. |
| `inputs_public` | true / false | Whether the drawing itself can be downloaded. |

Check any file against the layout with:

```bash
python scripts/check_schema.py examples/sample_questions.jsonl
```

## What the layout does not carry

- **How a benchmark grades.** Exact match, a tolerance, an LLM judge or a code path: that lives in each
  benchmark's own harness, not in these files.
- **The drawings.** `inputs` are links. DrawingVQA's drawings are private, so its `inputs` are empty and the
  image ids it names are in `meta.images`.
- **A position.** No field holds a box or a point, because no benchmark converted here has one in its key.

## The other schema in this repo

[`hypotheses/SCHEMA.md`](hypotheses/SCHEMA.md) and `hypotheses/schema.json` are a different thing: the extra fields a
question and a model run would need so that the failure hypotheses can be tested against each other.
