# hypotheses/: why models fail on AEC questions

| File | What it is |
|---|---|
| `SUMMARY.md` | What the pilot data say about each hypothesis: supported, contradicted, open. **Read this first.** |
| `HYPOTHESES.md` | The eleven competing explanations, what would support or refute each, where they are confounded, and what data would separate them. |
| `SCHEMA.md`, `schema.json` | The question and run fields that let the hypotheses be tested against each other, and the crossings the data must contain. |
| `pilot/counting.json`, `pilot/counting_tables.txt` | AECV-Bench use case 1: 120 plans × 5 classes × 28 models. |
| `pilot/qa.json`, `pilot/qa_tables.txt` | AECV-Bench use case 2: 192 questions × 29 models, on the hand tags in `pilot/qa_tags.csv`. |
| `pilot/qa_blind_tags.json`, `pilot/qa_blind_tables.txt` | The same analysis on a second, blind tagging (`pilot/blind_tags.csv`). |
| `pilot/tag_agreement.json` | Agreement between the two taggings. |
| `pilot/key_audit.csv`, `pilot/rescore_with_audit.json` | The audit of 17 disputed bedroom and toilet answers, and the scores before and after. |
| `pilot/LIT_RESULTS.md` | Published per-category numbers from the other benchmarks' papers, each with its table and a quote. |

Rerun, from the repo root (no API, no model):

```bash
python scripts/fetch.py AECV-Bench aecv-results
python scripts/convert.py
python scripts/fetch_aecv_images.py
python hypotheses/scripts/pilot_counting.py > hypotheses/pilot/counting_tables.txt
python hypotheses/scripts/pilot_qa.py > hypotheses/pilot/qa_tables.txt
python hypotheses/scripts/pilot_qa.py hypotheses/pilot/blind_tags.csv > hypotheses/pilot/qa_blind_tables.txt
python hypotheses/scripts/tag_agreement.py
python hypotheses/scripts/rescore_with_audit.py
```

`convert.py` needs every benchmark of the first batch in `raw/`; run `python scripts/fetch.py` first if only the
AECV files are there.

## What was changed for publication

The scripts print and store a few answer-key values. The published copies leave them out:

- `pilot/qa_tags.csv` and `pilot/blind_tags.csv` keep the true count of a count question only as a bucket
  (`<=4` or `>4`), and the free-text note column of the hand tags is gone.
- `pilot/key_audit.csv` has no column for the benchmark's own key. It keeps what the labels on the plan say, the
  number most models gave, the verdict and the corrected value.
- `pilot/counting.json` lists the plans where most models agree on a number that differs from the key, without
  the two numbers. The matching "e.g." tails are cut from `pilot/counting_tables.txt`.

Running `pilot_counting.py` writes the full versions again. Do not commit those.

AECV-Bench has no licence file. Its plans, questions and answers are not in this repo.
