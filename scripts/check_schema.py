"""Check that question files follow the common layout in SCHEMA.md (schema/question.schema.json).

  python scripts/check_schema.py examples/sample_questions.jsonl
  python scripts/check_schema.py questions count_find          folders: every *.jsonl inside

Standard library only. Checks, per row: the ten required fields are there, no unknown field, the types
are right, and ids are unique inside a file. Prints rows and failures per file; a file with zero rows, or
any failure, makes the exit code 2.

EXCLUDED DIMENSION: what the fields say. A row can pass with a wrong answer or a dead link.
"""

import json
import sys
from pathlib import Path

REQUIRED = {"benchmark": str, "id": str, "task": str, "question": str, "instruction": (str, type(None)),
            "options": (list, type(None)), "inputs": list, "language": str, "meta": dict}
OPTIONAL = {"ask": str, "asset": str, "exemplar": (dict, type(None)), "inputs_public": bool}
ASKS = ("count", "count with a condition", "find")


def problems(r: dict) -> list[str]:
    out = [f"missing {k}" for k in list(REQUIRED) + ["answer"] if k not in r]
    out += [f"unknown field {k}" for k in r if k not in REQUIRED and k not in OPTIONAL and k != "answer"]
    for k, t in {**REQUIRED, **OPTIONAL}.items():
        if k in r and not isinstance(r[k], t):
            out.append(f"{k} is {type(r[k]).__name__}")
    for o in r.get("options") or []:
        if not (isinstance(o, str) or (isinstance(o, dict) and {"label", "type", "content"} <= set(o))):
            out.append("an option is neither text nor {label, type, content}")
            break
    if any(not isinstance(i, str) for i in r.get("inputs") or []):
        out.append("an input is not a link")
    if "ask" in r and r["ask"] not in ASKS:
        out.append(f"ask is {r['ask']!r}")
    return out


def main() -> int:
    files: list[Path] = []
    for a in sys.argv[1:]:
        p = Path(a)
        files += sorted(p.glob("*.jsonl")) if p.is_dir() else [p]
    if not files:
        print("usage: check_schema.py <file.jsonl or folder> ...")
        return 2
    bad = 0
    for f in files:
        rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        fails = [(r.get("id"), p) for r in rows if (p := problems(r))]
        ids = [r.get("id") for r in rows]
        dup = len(ids) - len(set(ids))
        print(f"{f}: {len(rows)} rows, {len(fails)} with problems, {dup} repeated ids"
              + (f"; first: {fails[0]}" if fails else ""))
        if not rows or fails or dup:
            bad = 1
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
