"""Draw the fixed hand-check sample for region_needs.py and print it WITHOUT Jev's answers, so the person
checking labels it blind. Then compare a labels file against Jev.

  python region_check_sample.py show
  python region_check_sample.py compare <labels.json>     # {"<benchmark>|<id>": ["drawing_view", ...]}

Sample (seed 7): AECV-Bench 2 floor plans + 8 sheet questions, DrawingVQA 10, AEC-Bench 1 per task family
(6 drawn), MechVQA 8, ArchSIBench 6, DesignQA 6.

EXCLUDED DIMENSION: the checker sees text only, as Jev does, so both share the blind spot of questions
whose wording does not say where the information is."""

import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # the repo root
REGIONS = ["drawing_view", "legend", "notes", "title_block", "revision_table", "schedule_table",
           "abbreviation_list", "sheet_index", "sheet_layout", "other_sheets", "other_document"]


def load(name: str) -> list[dict]:
    return [json.loads(x) for x in (BASE / "questions" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def sample() -> list[dict]:
    rnd = random.Random(7)
    aecv = load("AECV-Bench")
    out = rnd.sample([r for r in aecv if r["meta"]["use_case"] == 1], 2) + \
        rnd.sample([r for r in aecv if r["meta"]["use_case"] == 2], 8)
    out += rnd.sample(load("DrawingVQA"), 10)
    aec = load("AEC-Bench")
    fams = sorted({r["task"] for r in aec})
    out += [rnd.choice([r for r in aec if r["task"] == f]) for f in rnd.sample(fams, 6)]
    out += rnd.sample(load("MechVQA"), 8)
    out += rnd.sample(load("ArchSIBench"), 6)
    out += rnd.sample([r for r in load("DesignQA") if r["inputs"]], 6)
    return out


def main() -> int:
    s = sample()
    if sys.argv[1] == "show":
        for r in s:
            a = r["answer"] if isinstance(r["answer"], str) else json.dumps(r["answer"])
            opts = r.get("options")
            print(f"[{r['benchmark']}|{r['id']}] {r['task']}")
            print(f"   Q: {r['question'][:700]!r}")
            if opts:
                print(f"   options: {json.dumps(opts, ensure_ascii=False)[:300]}")
            print(f"   A: {a[:300]!r}")
        print(f"{len(s)} questions")
        return 0 if s else 2
    labels = {k: v for k, v in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")).items()
              if not k.startswith("_")}
    jev = {f"{x['benchmark']}|{x['id']}": x for x in
           map(json.loads, (BASE / "analysis/region_needs/jev.jsonl").read_text(encoding="utf-8").splitlines())}
    keys = [f"{r['benchmark']}|{r['id']}" for r in s]
    missing = [k for k in keys if k not in labels or k not in jev]
    if missing:
        print("missing labels or Jev answers:", missing)
        return 2
    agree_q = 0
    per = {g: [0, 0, 0, 0] for g in REGIONS}  # both, only me, only Jev, neither
    rows = []
    for k in keys:
        mine = set(labels[k])
        if mine == {"not a drawing"}:
            ok = jev[k]["picture_kind"] != "drawing"
            agree_q += ok
            rows.append((k, ok, "not a drawing", jev[k]["picture_kind"]))
            continue
        theirs = {g for g in REGIONS if jev[k]["needs"][g] > 0.5}
        for g in REGIONS:
            per[g][0 if g in mine and g in theirs else 1 if g in mine else 2 if g in theirs else 3] += 1
        # a drawing shown beside CAD views (DesignQA) is a drawing either way
        ok = mine == theirs and jev[k]["picture_kind"] in ("drawing", "mixed")
        agree_q += ok
        rows.append((k, ok, sorted(mine), sorted(theirs)))
    print(f"exact agreement on the region set: {agree_q} of {len(keys)}")
    for g, (both, me, them, neither) in per.items():
        if both + me + them:
            print(f"  {g:17} both {both:3}  only mine {me:3}  only Jev {them:3}  neither {neither:3}")
    for k, ok, a, b in rows:
        if not ok:
            print(f"  DIFF {k}: mine {a} | Jev {b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
