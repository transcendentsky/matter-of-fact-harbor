#!/usr/bin/env python3
"""Prepare the Matter-of-Fact Harbor tasks locally.

Uses the official data committed under ``data/`` (or fetches a missing file at
the pinned commit), verifies the three full official splits, and generates
Harbor tasks for all Train/Validation/Test claims. Generated tasks contain the
gold labels and must stay out of git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPSTREAM = "https://github.com/cognitiveailab/matter-of-fact"
COMMIT = "a012d8182fbf25434c4389102e81ad282528a100"
RAW = f"https://raw.githubusercontent.com/cognitiveailab/matter-of-fact/{COMMIT}"

FILES = {
    "test": ("benchmark/matteroffact.test.20242025.4446.json", "matteroffact.test.20242025.4446.json", 4446),
    "train": ("benchmark/matteroffact.train.2022.1376.json", "matteroffact.train.2022.1376.json", 1376),
    "validation": ("benchmark/matteroffact.validation.2023.2538.json", "matteroffact.validation.2023.2538.json", 2538),
}
SHOTS = ("models/20-shot-prompt.trainingset.json", "20-shot-prompt.trainingset.json", 20)
SHA256 = {
    "matteroffact.test.20242025.4446.json": "33e48613e4722b5f951eec195609eb00530a7629637f2eba7644a8d7dd7bca91",
    "matteroffact.train.2022.1376.json": "4302a25d0924a1451c973c841864c7d6ad0b8678b8af93028633e332dd489969",
    "matteroffact.validation.2023.2538.json": "3f70d24dd58cc0a5a45951c39cdaeb480ebd45a8fa1d8e91fb1628c6fa4de791",
    "20-shot-prompt.trainingset.json": "07c03d5aa4a1cc0863312e4e0c53e41ea5326b1a20a8e3bb44fc9b15d89230d9",
}


def verify_sha256(path: Path) -> None:
    expected = SHA256.get(path.name)
    if expected is None:
        return
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"sha256 mismatch for {path}: {actual} != {expected}")


def say(msg: str) -> None:
    print(f"[matter-of-fact] {msg}", flush=True)


def task_id(claim_id: str) -> str:
    """Return the neutral public task id for an official claim id.

    The official claim ids end in _T or _F, which encodes the gold label. The
    public split manifests and task directories must not expose it; the official
    claim id and label stay in the generated tests/reference.json.
    """
    return "mof-" + hashlib.sha256(claim_id.encode("utf-8")).hexdigest()[:12]


def download(data_dir: Path) -> dict[str, list[dict]]:
    data_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, list[dict]] = {}
    for split, (src, name, expected) in FILES.items():
        path = data_dir / name
        if not path.is_file():
            say(f"downloading {src}")
            urllib.request.urlretrieve(f"{RAW}/{src}", path)
        verify_sha256(path)
        rows = json.loads(path.read_text(encoding="utf-8"))
        if len(rows) != expected:
            raise SystemExit(f"{split}: expected {expected} claims, found {len(rows)}")
        pos = sum(1 for x in rows if x["gold_label"])
        if pos * 2 != len(rows):
            raise SystemExit(f"{split}: expected balanced labels, found {pos}/{len(rows)-pos}")
        result[split] = rows
        say(f"{split}: {len(rows)} claims, true={pos}, false={len(rows)-pos}")
    shots_path = data_dir / SHOTS[1]
    if not shots_path.is_file():
        say(f"downloading {SHOTS[0]}")
        urllib.request.urlretrieve(f"{RAW}/{SHOTS[0]}", shots_path)
    verify_sha256(shots_path)
    shots = json.loads(shots_path.read_text(encoding="utf-8"))
    if len(shots) != SHOTS[2]:
        raise SystemExit(f"expected 20 shots, found {len(shots)}")
    say(f"20-shot examples: {len(shots)}")
    return result


def load_shots(data_dir: Path) -> list[dict]:
    return json.loads((data_dir / SHOTS[1]).read_text(encoding="utf-8"))


def build_prompt(claim: dict, shots: list[dict]) -> str:
    """Mirror the official main_llm_baseline.py prompt in run_smoke.py."""
    p = (
        "You are ScientistGPT, the most advanced automated scientific discovery "
        "and inference system in the world. You can use your enormous intellect "
        "to solve any scientific problem, and always do so by breaking the problem "
        "down into its finest details.  You are accurate, faithful, and act with "
        "the highest scientific integrity.\n\n"
        "# Task\n"
        "Your task is to consider a scientific claim, and determine whether how it "
        "is true/feasible, or false/infeasible. You must also provide a brief "
        "explanation as to why you consider the claim more likely to be "
        "true/feasible or false/infeasible.\n"
        "If you consider the claim more likely to be true/feasible, then you should "
        "output True. If you consider the claim more likely to be false/infeasible, "
        "then you should output False.\n"
        "The claim is provided below.\n\n"
        "# Claim\n"
        "The scientific claim for you to evaluate is:\n"
        "```\n"
        f"{claim['claim_text']}\n"
        "```\n\n"
    )
    if shots:
        p += (
            "# Examples\n"
            f"Below are {len(shots)} examples of claims and their evaluations.\n"
            "```\n"
            f"{json.dumps(shots, indent=4, ensure_ascii=False)}\n"
            "```\n\n"
        )
    p += (
        "# Why you are doing this\n"
        "You are part of an automated scientific discovery system, that aims to "
        "perform scientific discovery tasks that could provide large positive "
        "benefits to humanity, through the discovery of new knowledge and the "
        "creation of new scientific artifacts.\n"
        "This is a very important task, and you must do it with the utmost care, "
        "attention to detail, accuracy, and scientific integrity.  Please do not "
        "hallucinate.\n"
        "Performing poorly on this task is a critical failure, and may result in "
        "highly negative consequences.\n\n"
        "# Output format\n"
        "Please produce your output in JSON format, between a single set of "
        "codeblocks (```).  Your output must be valid JSON, as it will be "
        "automatically parsed, and if it is not valid JSON then this will be a "
        "critical failure.\n"
        "You can (and are encouraged to) think and plan before writing the JSON, "
        "and can write text before the codeblock to help you think, to produce "
        "deductions/answers of the highest quality.  But the text inside the "
        "codeblock must be valid JSON.\n\n"
        "# Output description\n"
        "Your output must be in the following format:\n"
        "A dictionary with 2 main keys: `claim_true_or_false` and `explanation`.\n"
        "- `claim_true_or_false` is a boolean, that is True if you believe the "
        "claim is more likely true/feasible, or False if you believe the claim is "
        "more likely false/infeasible.\n"
        "- `explanation` is a string, that is a brief explanation as to why you "
        "consider the claim is true or false.\n\n"
        "# Example output\n"
        "```\n"
        '{\n    "claim_true_or_false": True or False,\n'
        '    "explanation": "The claim is {true/feasible, false/infeasible} "\n'
        'because..."\n}\n'
        "```\n\n"
        "Please produce your output now.\n"
    )
    return p


def task_toml(task: str, split: str) -> str:
    return f'''schema_version = "1.4"
source = "Matter-of-Fact {task}"

[metadata]
benchmark = "matter-of-fact"
upstream = "{UPSTREAM}"
upstream_commit = "{COMMIT}"
case_id = "{task}"
split = "{split}"
judges = ["rule"]
reward = "1 if the parsed claim label equals the official gold label, else 0"

[verifier]
timeout_sec = 120.0
environment_mode = "shared"

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 900.0
cpus = 2
memory_mb = 4096
storage_mb = 10240
network_mode = "public"
'''


def generate(claim: dict, task: str, split: str, out: Path, shots: list[dict], force: bool) -> None:
    task_dir = out / split / "tasks" / task
    if task_dir.exists():
        if not force:
            return
        shutil.rmtree(task_dir)
    (task_dir / "environment" / "case").mkdir(parents=True)
    (task_dir / "tests").mkdir(parents=True)
    (task_dir / "task.toml").write_text(task_toml(task, split), encoding="utf-8")
    (task_dir / "instruction.md").write_text((HERE / "templates" / "instruction.md").read_text(encoding="utf-8"), encoding="utf-8")
    (task_dir / "environment" / "Dockerfile").write_text((HERE / "templates" / "Dockerfile").read_text(encoding="utf-8"), encoding="utf-8")
    (task_dir / "environment" / "case" / "task.md").write_text(build_prompt(claim, shots), encoding="utf-8")
    for name in ("verify.py", "test.sh"):
        target = task_dir / "tests" / name
        shutil.copy2(HERE / "templates" / name, target)
        target.chmod(0o755)
    reference = {
        "task_id": task,
        "claim_id": claim["claim_id"],
        "gold_label": bool(claim["gold_label"]),
        "split": split,
    }
    (task_dir / "tests" / "reference.json").write_text(json.dumps(reference, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepare Matter-of-Fact Harbor tasks")
    ap.add_argument("--data-dir", default=str(HERE / "data"), help="official data directory")
    ap.add_argument("--splits", default=str(HERE / "splits"), help="split manifest directory")
    ap.add_argument("--out", default=str(HERE / "generated"), help="generated output root")
    ap.add_argument("--split", default="train,validation,test", help="comma-separated splits to generate (train,validation,test)")
    ap.add_argument("--limit", type=int, default=0, help="generate only the first N claims per split (debug)")
    ap.add_argument("--force", action="store_true", help="regenerate existing tasks")
    args = ap.parse_args()

    data_dir = Path(args.data_dir).resolve()
    data = download(data_dir)
    shots = load_shots(data_dir)
    by_task: dict[str, dict[str, dict]] = {}
    for split, rows in data.items():
        mapping: dict[str, dict] = {}
        for row in rows:
            tid = task_id(row["claim_id"])
            if tid in mapping:
                raise SystemExit(f"{split}: task-id collision for {tid}")
            mapping[tid] = row
        by_task[split] = mapping

    out = Path(args.out).resolve()
    requested = [s.strip() for s in args.split.split(",") if s.strip()]
    total = 0
    for split in requested:
        manifest_path = Path(args.splits) / f"{split}.json"
        if not manifest_path.is_file():
            raise SystemExit(f"missing split manifest {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        claims = manifest.get("claims") or []
        if len(claims) != manifest.get("n"):
            raise SystemExit(f"{split}: manifest n mismatch")
        selected = claims[: args.limit] if args.limit else claims
        selected_tasks: list[tuple[str, dict]] = []
        for item in selected:
            tid = item.get("task_id")
            if not tid:
                raise SystemExit(f"{split}: split manifest item has no task_id")
            claim = by_task.get(split, {}).get(tid)
            if claim is None:
                raise SystemExit(f"{split}: task {tid} not found in the official data")
            selected_tasks.append((tid, claim))
        if not args.limit:
            pos = sum(1 for _, c in selected_tasks if c["gold_label"])
            neg = len(selected_tasks) - pos
            if (pos, neg) != (manifest.get("pos"), manifest.get("neg")) or len(selected_tasks) != manifest.get("n"):
                raise SystemExit(f"{split}: selected label balance {pos}/{neg} does not match the manifest")
        for tid, claim in selected_tasks:
            generate(claim, tid, split, out, shots, args.force)
            total += 1
        say(f"{split}: generated {len(selected_tasks)} tasks under {out / split / 'tasks'}")

    say(f"done: {total} generated tasks under {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
