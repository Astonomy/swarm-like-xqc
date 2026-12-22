"""Check published submissions and aggregates without starting Blender or a model."""
import csv
import hashlib
import json
from pathlib import Path

from experiment.check_modules import check

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def read_csv(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    meta = json.loads((RESULTS / "metadata.json").read_bytes())
    for arm in "ABC":
        errors = check(RESULTS / arm)
        require(not errors, f"{arm}: {errors}")
    for name, expected in meta["sha256"].items():
        with (RESULTS / "C" / name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == expected, name)
    brief = (ROOT / "experiment/brief.md").read_text(encoding="utf8")
    require(hashlib.sha256(brief.encode()).hexdigest() == meta["task_sha256"], "Task changed")
    usage, workers = read_csv("usage.csv"), read_csv("workers.csv")
    expected = {("A", "initial"), ("B", "initial"), ("C", "initial"), ("C", "repair1")}
    require(len(usage) == 4 and {(r["arm"], r["phase"]) for r in usage} == expected, "Phases")
    for row in usage:
        for model in ("codex", "qwen"):
            require(int(row[model+"_in"]) + int(row[model+"_out"]) == int(row[model+"_total"]),
                    f"Usage mismatch in {row['arm']} {row['phase']}")
        if row["arm"] != "C":
            continue
        cohort = [w for w in workers if w["phase"] == row["phase"]]
        require(len(cohort) == int(row["native_children"]), "Worker count")
        for key, field in (("input", "qwen_in"), ("output", "qwen_out")):
            require(sum(int(w[key]) for w in cohort) == int(row[field]), field)
        require(sum(int(w["completed"]) for w in cohort) + int(row["qwen_errors"])
                == int(row["qwen_calls"]), "Request count")
    print("PASS: A/B/C static checks, artifact hashes, task hash and token totals")


if __name__ == "__main__":
    main()
