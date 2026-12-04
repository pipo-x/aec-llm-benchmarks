"""Does Jev give the same answers twice? Re-ask a fixed sample (seed 11) of 100 drawing questions outside
ArchSIBench with exactly the requests region_needs.py sent, and compare with jev.jsonl: the region category,
each region's yes/no at 0.5, and the largest change in any probability.

  python check_region_stability.py

Writes analysis/region_needs/stability.json. Text only, like the main run; no images are sent.

EXCLUDED DIMENSION: whether the answers are right (that is the hand check); this measures repeatability."""

import asyncio
import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region_needs as R  # noqa: E402

PER = {"AECV-Bench": 25, "DrawingVQA": 25, "MechVQA": 25, "AEC-Bench": 15, "DesignQA": 10}


async def main() -> int:
    from typesafe_sdk import AsyncTypeSafeClient
    first = {(x["benchmark"], x["id"]): x for x in
             map(json.loads, (R.OUT / "jev.jsonl").read_text(encoding="utf-8").splitlines())}
    rnd = random.Random(11)
    pick = []
    for b, n in PER.items():
        rows = [r for r in R.load(b) if R.input_kind(r) in ("picture", "pdf")
                and first[(b, r["id"])]["picture_kind"] in R.DRAWN]
        pick += rnd.sample(rows, n)
    qs = R.questions()
    sem = asyncio.Semaphore(8)
    again = {}
    async with AsyncTypeSafeClient(model=R.MODEL) as client:
        async def one(r):
            async with sem:
                res = await client.system_one(state=R.state_for(r), questions=qs)
            again[(r["benchmark"], r["id"])] = {k.removeprefix("needs_"): v.noul for k, v in res.nouls.items()}
        await asyncio.gather(*(one(r) for r in pick))
    same_cat = flips = 0
    maxdiff = 0.0
    per_b = collections.Counter()
    for k, n2 in again.items():
        n1 = first[k]["needs"]
        same = R.category({"needs": n1}) == R.category({"needs": n2})
        same_cat += same
        per_b[k[0]] += same
        flips += sum((n1[g] > 0.5) != (n2[g] > 0.5) for g in n1)
        maxdiff = max(maxdiff, max(abs(n1[g] - n2[g]) for g in n1))
    out = {"asked": len(again), "same_category": same_cat, "yes_no_flips": flips,
           "answers_compared": len(again) * len(R.REGIONS | {"no_picture": ""}), "max_probability_change": round(maxdiff, 3),
           "same_category_by_benchmark": {b: f"{per_b[b]}/{n}" for b, n in PER.items()}}
    (R.OUT / "stability.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if len(again) == sum(PER.values()) else 2


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
