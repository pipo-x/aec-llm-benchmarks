"""Download each benchmark's question files from its own home into raw/, at the commit this review used.

  python scripts/fetch.py                 the 11 benchmarks
  python scripts/fetch.py count-find      BlueprintSymVL, PIDQA and Circuit-VQA, for scripts/count_find.py
  python scripts/fetch.py aecv-results    AECV-Bench's published per-model results, for hypotheses/ and harness/
  python scripts/fetch.py extras          CLE, RedlineBench and the ContractorOS score pages, for question_map/
  python scripts/fetch.py AECBench CEQuest      any target or group by name
  python scripts/fetch.py list            print the targets

Download only: nothing fetched is imported or executed. Every target prints how many files it wrote; a
target that writes zero files, or a failed download, makes the exit code 2. Files already on disk are kept.

Needs `curl` on the PATH (curl, not urllib: some Python builds ship without a CA bundle). The GitHub file
lists come from the public API without a login, which allows 60 requests an hour.

EXCLUDED DIMENSION: whether a source has changed since. GitHub and Hugging Face files are pinned to a commit.
Four are not pinned and are fetched as they are today: DrawingVQA's rows (the Hugging Face datasets server
has no revision), the Zenodo zip (checked by md5 instead), and the CLE and ContractorOS web pages.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.parse import quote

BASE = Path(__file__).resolve().parents[1]  # the repo root
RAW = BASE / "raw"
SNAPSHOT = "2026-11-07"  # folder name the question_map scripts read; the day those three sources were saved

GH = {  # benchmark -> (GitHub repo, commit)
    "AECBench": ("ArchiAI-LAB/AECBench", "e1ef3c637f2150a81d99f9dc19bc2be3bf1a7c77"),
    "AECV-Bench": ("AECFoundry/AECV-Bench", "e6f93644e351cec11bbe02c4358ba8b3ccbae140"),
    "AEC-Bench": ("nomic-ai/aec-bench", "3f50ae80516422138ea643236cf145f978245cbb"),
    "CEQuest": ("mlsysx/CEQuest", "e9ae91373d9563b9c364cb7d797ce1350712ae47"),
    "DrafterBench": ("Eason-Li-AIS/DrafterBench", "b51240565c642cf8d848c08bf72107c7b06daec4"),
    "LLM-BEM-Engineer": ("Gangjiang1/LLM-BEM-Engineer_Benchmark", "dab1bfa19cea8fc908939b3b717c09a8adfcbedc"),
    "DrawingVQA": ("joonv2/DrawingVQA", "5ac7bdb07eaaf507f6d6bee96b627db3545e3cd8"),
    "MechVQA": ("xiaofengShi/MechVQA", "c8d61513aef05b4f5d117bb0c6d1a055451d6f33"),
    "DesignQA": ("anniedoris/design_qa", "dd909455afb9a6023917b3b68fc88dab943721a1"),
    "PIDQA": ("mgupta70/PIDQA", "570facf635653c2cf67b7dd80c10cd30bac94b65"),
}
HF = {  # benchmark -> (Hugging Face dataset, revision)
    "DrafterBench": ("Eason666/DrafterBench", "2617fdff292b"),
    "IFC-Bench": ("sylvainHellin/ifc-bench", "9ba471a3e38b"),
    "ArchSIBench": ("ArchSIBench/ArchSIBench", "96c8aeef3f17"),
    "DrawingVQA": ("S2-MIND/DrawingVQA", "8b8a8e480ec6"),
    "RedlineBench": ("feichtb/redlinebench", "1f22553e"),
}
failed: list[str] = []


def get(url: str, dest: Path) -> bool:
    """Fetch one URL to dest. An existing non-empty file is kept. Returns True if the file is there."""
    if dest.exists() and dest.stat().st_size > 0:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["curl", "-sSfL", "--retry", "2", "-m", "300", "-A", "aec-llm-benchmarks-fetch", url, "-o", str(dest)])
    if r.returncode != 0 or not dest.exists() or dest.stat().st_size == 0:
        dest.unlink(missing_ok=True)
        failed.append(url)
        print(f"  FAILED {url}")
        return False
    return True


def gh_url(bench: str, path: str) -> str:
    repo, sha = GH[bench]
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{quote(path)}"


def hf_url(bench: str, path: str) -> str:
    ds, rev = HF[bench]
    return f"https://huggingface.co/datasets/{ds}/resolve/{rev}/{quote(path)}"


def gh_tree(bench: str) -> list[str]:
    """Every file path in the repo at the pinned commit (kept in raw/.trees/ so the API is asked once)."""
    repo, sha = GH[bench]
    cache = RAW / ".trees" / f"{bench}.json"
    if not get(f"https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1", cache):
        return []
    tree = json.loads(cache.read_text(encoding="utf-8"))
    if tree.get("truncated"):
        print(f"  {bench}: GitHub cut the file list short; some files may be missed")
    return [t["path"] for t in tree["tree"] if t["type"] == "blob"]


def done(name: str, folder: Path) -> None:
    n = sum(1 for p in folder.rglob("*") if p.is_file()) if folder.exists() else 0
    print(f"{name}: {n} files in {folder.relative_to(BASE)}")
    if n == 0:
        failed.append(f"{name}: zero files")


def aecbench() -> None:
    d = RAW / "AECBench"
    for p in [p for p in gh_tree("AECBench") if re.match(r"data/one-shot/.*\.json$", p)] + ["README.md", "LICENSE"]:
        get(gh_url("AECBench", p), d / p)
    done("AECBench", d)


def aecv() -> None:
    """Labels, counting answer keys and the prompt code (read with `ast` by convert.py, never run)."""
    d = RAW / "AECV-Bench"
    tree = gh_tree("AECV-Bench")
    if tree:
        d.mkdir(parents=True, exist_ok=True)
        (d / "tree.txt").write_text("\n".join(tree) + "\n", encoding="utf-8")  # convert.py finds the image paths here
    keep = re.compile(r"data/Use Case 2 .*/labels/.*\.json$|data/Use Case 1 .*/metadata\.json$|src/.*\.py$|"
                      r"run_(object_counting|qa)_benchmark\.py$|README\.md$")
    for p in tree:
        if keep.match(p):
            get(gh_url("AECV-Bench", p), d / p)
    done("AECV-Bench", d)


def aecv_results() -> None:
    """The per-model counting CSVs, QA answer CSVs and QA judge CSVs the AECV-Bench authors publish."""
    d = RAW / "AECV-Bench/results"
    keep = re.compile(r"(benchmark_result_object_counting|benchmark_result_qa|results/qa_llm_judge_results)/.*\.(csv|json|txt)$")
    for p in gh_tree("AECV-Bench"):
        if keep.match(p):
            get(gh_url("AECV-Bench", p), d / p)
    for sub in ("benchmark_result_object_counting", "benchmark_result_qa", "results/qa_llm_judge_results"):
        done(f"AECV-Bench results, {sub}", d / sub)


def aec_bench() -> None:
    """The whole repo as one tarball (the tasks folder holds 196 task folders)."""
    d = RAW / "aec-bench"
    repo, sha = GH["AEC-Bench"]
    if not any(p.is_dir() for p in d.glob("*")) and get(f"https://api.github.com/repos/{repo}/tarball/{sha}", d / "repo.tar.gz"):
        with tarfile.open(d / "repo.tar.gz") as t:
            t.extractall(d, filter="data")  # "data": plain files only, no links or paths outside d (Python 3.12+)
        (d / "repo.tar.gz").unlink()
    done("AEC-Bench", d)


def cequest() -> None:
    d = RAW / "CEQuest"
    for p in ("CEQuest_v0.1.json", "README.md", "LICENSE"):
        get(gh_url("CEQuest", p), d / p)
    done("CEQuest", d)


def drafterbench() -> None:
    d = RAW / "DrafterBench"
    tasks = ["add_table", "add_text", "add_vector", "delete_vector", "map_table", "map_text", "map_vector",
             "refresh_table", "refresh_text", "refresh_vector", "revise_table", "revise_text"]
    for t in tasks:
        get(hf_url("DrafterBench", f"drafter_tasks/{t}.json"), d / f"drafter_tasks/{t}.json")
        get(gh_url("DrafterBench", f"prompts/{t}.txt"), d / f"prompts/{t}.txt")  # the system prompt of each task type
    get(hf_url("DrafterBench", "README.md"), d / "README.md")
    done("DrafterBench", d)


def ifc_bench() -> None:
    d = RAW / "IFC-Bench"
    for p in ("questions/ifc-bench-v2.csv", "questions/ifc-bench-v1.csv", "questions/eval-split-hellin2026.csv",
              "README.md", "LICENSE"):
        get(hf_url("IFC-Bench", p), d / p)
    done("IFC-Bench", d)


def llm_bem() -> None:
    """The prompts live in two .py files (read with `ast` by convert.py, never run)."""
    d = RAW / "LLM-BEM-Engineer"
    for p in ("detailed_prompt_test/detailed_prompts.py", "general_prompt_test/general_prompts.py", "README.md"):
        get(gh_url("LLM-BEM-Engineer", p), d / p)
    done("LLM-BEM-Engineer", d)


def drawingvqa() -> None:
    """The 92 questions as JSON rows from the Hugging Face datasets server. The drawings are not public."""
    d = RAW / "DrawingVQA"
    get("https://datasets-server.huggingface.co/rows?dataset=S2-MIND/DrawingVQA&config=default&split=benchmark"
        "&offset=0&length=100", d / "rows.json")
    get(hf_url("DrawingVQA", "README.md"), d / "README_hf.md")
    get(gh_url("DrawingVQA", "README.md"), d / "README.md")
    done("DrawingVQA", d)


def archsibench() -> None:
    d = RAW / "ArchSIBench"
    for p in ("questions.json", "README.md"):
        get(hf_url("ArchSIBench", p), d / p)
    done("ArchSIBench", d)


def mechvqa() -> None:
    d = RAW / "MechVQA"
    for p in ("benchmark_data/vqa_benchmark/mechvqa_benchmark.jsonl", "benchmark_data/RELEASE_CHECK.md", "README.md", "LICENSE"):
        get(gh_url("MechVQA", p), d / p)
    done("MechVQA", d)


def designqa() -> None:
    d = RAW / "DesignQA"
    for p in ("dataset/rule_extraction/rule_retrieval_qa.csv", "dataset/rule_extraction/rule_compilation_qa.csv",
              "dataset/rule_comprehension/rule_definition_qa.csv", "dataset/rule_comprehension/rule_presence_qa.csv",
              "dataset/rule_compliance/rule_dimension_qa/context/rule_dimension_qa_context.csv",
              "dataset/rule_compliance/rule_dimension_qa/detailed_context/rule_dimension_qa_detailed_context.csv",
              "dataset/rule_compliance/rule_functional_performance_qa/rule_functional_performance_qa.csv", "README.md"):
        get(gh_url("DesignQA", p), d / p)
    done("DesignQA", d)


def blueprintsymvl() -> None:
    """Zenodo record 17250377 (CC BY 4.0), one 6.2 MB zip, unpacked into raw/BlueprintSymVL/unz/."""
    d = RAW / "BlueprintSymVL"
    z = d / "BlueprintSymVL.zip"
    if get("https://zenodo.org/records/17250377/files/BlueprintSymVL.zip", z):
        md5 = hashlib.md5(z.read_bytes()).hexdigest()
        if not md5.startswith("9b3990a2a0cc"):
            failed.append("BlueprintSymVL: md5 differs")
            print(f"  BlueprintSymVL.zip md5 {md5} is not the 9b3990a2a0cc... this review read")
        if not (d / "unz").exists():
            with zipfile.ZipFile(z) as f:
                root = (d / "unz").resolve()
                for m in f.infolist():  # refuse any member that would land outside unz/
                    if not (root / m.filename).resolve().is_relative_to(root):
                        raise SystemExit(f"unsafe path in zip: {m.filename}")
                f.extractall(root)
    done("BlueprintSymVL", d)


def pidqa() -> None:
    d = RAW / "PIDQA"
    for src, dst in (("Simple Counting/simple_counting.csv", "simple_counting.csv"),
                     ("Spatial Counting/spatial_counting.csv", "spatial_counting.csv"),
                     ("LICENSE", "LICENSE"), ("README.md", "README.md")):
        get(gh_url("PIDQA", src), d / dst)
    done("PIDQA", d)


def circuitvqa() -> None:
    """Test-split counting questions from a Hugging Face re-upload; see fetch_circuitvqa_counts.py."""
    d = RAW / "CircuitVQA"
    d.mkdir(parents=True, exist_ok=True)
    if not (d / "test_counting.jsonl").exists():
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("fetch_circuitvqa_counts.py")), str(d / "test_counting.jsonl")])
        if r.returncode != 0:
            failed.append("Circuit-VQA")
    done("Circuit-VQA", d)


def redlinebench() -> None:
    d = RAW / "RedlineBench" / SNAPSHOT
    for p in ("README.md", "benchmark-answer-key.md", "prompts/review.txt", "data/issues.csv", "data/issue_scores.csv",
              "data/runs.csv", "data/model_summary.jsonl"):
        get(hf_url("RedlineBench", p), d / p)
    done("RedlineBench", d)


def cle() -> None:
    """Construction's Last Exam v2: the answers page's data file (a JS file holding one JSON object)."""
    d = RAW / "CLE" / SNAPSHOT
    get("https://cle.togal.ai/v2/answers-data/data.js", d / "v2data.js")
    done("CLE", d)


def contractoros() -> None:
    """Three published score pages. The questions behind them are not public."""
    d = RAW / "ContractorOS" / SNAPSHOT
    for url, name in (("https://contractoros.build/benchmarks/", "main.html"),
                      ("https://contractoros.build/benchmarks/takeoff/", "takeoff.html"),
                      ("https://contractoros.build/benchmarks/construction-management/", "construction-management.html")):
        get(url, d / name)
    done("ContractorOS", d)


TARGETS = {
    "AECBench": aecbench, "AECV-Bench": aecv, "AEC-Bench": aec_bench, "CEQuest": cequest, "DrafterBench": drafterbench,
    "IFC-Bench": ifc_bench, "LLM-BEM-Engineer": llm_bem, "DrawingVQA": drawingvqa, "ArchSIBench": archsibench,
    "MechVQA": mechvqa, "DesignQA": designqa,
    "BlueprintSymVL": blueprintsymvl, "PIDQA": pidqa, "Circuit-VQA": circuitvqa,
    "aecv-results": aecv_results,
    "RedlineBench": redlinebench, "CLE": cle, "ContractorOS": contractoros,
}
GROUPS = {
    "benchmarks": ["AECBench", "AECV-Bench", "AEC-Bench", "CEQuest", "DrafterBench", "IFC-Bench", "LLM-BEM-Engineer",
                   "DrawingVQA", "ArchSIBench", "MechVQA", "DesignQA"],
    "count-find": ["BlueprintSymVL", "PIDQA", "Circuit-VQA"],
    "extras": ["RedlineBench", "CLE", "ContractorOS"],
}


def main() -> int:
    args = sys.argv[1:] or ["benchmarks"]
    if args == ["list"]:
        for g, names in GROUPS.items():
            print(f"{g}: {', '.join(names)}")
        print("aecv-results")
        return 0
    names: list[str] = []
    for a in args:
        if a in GROUPS:
            names += GROUPS[a]
        elif a in TARGETS:
            names.append(a)
        else:
            print(f"unknown target {a!r}; try: python scripts/fetch.py list")
            return 2
    for n in names:
        TARGETS[n]()
    if failed:
        print(f"\n{len(failed)} problem(s): {failed[:5]}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
