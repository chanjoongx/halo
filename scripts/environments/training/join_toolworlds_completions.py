"""Join a toolworlds run's saved completions to their tasks and verdicts, and check the join.

The environment writes the task id, the grades and the verifier's verdict into ``reward_details`` (key
``toolworlds``), which the trainer saves with each completion. For every row this script rebuilds the task from its id
and checks that the row's prompt is that task's text, and that the saved reward is the saved grade. Per step it prints
the means of the verdicts, to set beside the step's logged ``outcome/*`` metrics. ``--output`` writes one JSONL line
per row: step, task id, kind, grades, reward, advantage and the verdict.

    python -m scripts.environments.training.join_toolworlds_completions <completions dir> [--output rows.jsonl]
"""

import argparse
import collections
import glob
import json
import os
import statistics

import pyarrow.parquet as pq

from toolworlds.params import GeneratorParams
from toolworlds.rows import generate_rows

# ``toolworlds.environment.RECORD_KEY``; that module imports Halo, which this script does not need.
RECORD_KEY = "toolworlds"


def _task_text(task_id: str, params_version: str, cache: dict) -> str:
    if task_id not in cache:
        vocabulary, skin, seed = task_id.split("/")
        params = GeneratorParams()
        if params.version != params_version:
            raise SystemExit(f"{task_id} was built with params {params_version}, the package has {params.version}")
        cache[task_id] = generate_rows(vocabulary, skin, range(int(seed), int(seed) + 1), params)[0]["prompt"]
    return cache[task_id]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("completions", help="the run's completions directory (completions_*/rank*.parquet)")
    parser.add_argument("--output", default=None, help="also write the joined rows to this JSONL file")
    args = parser.parse_args()
    files = sorted(glob.glob(os.path.join(args.completions, "completions_*", "rank*.parquet")))
    texts: dict[str, str] = {}
    by_step: dict[int, list[dict]] = collections.defaultdict(list)
    missing = prompt_mismatch = reward_mismatch = 0
    lines = []
    for path in files:
        for row in pq.read_table(path).to_pylist():
            record = json.loads(row["reward_details"] or "{}").get(RECORD_KEY)
            if record is None:
                missing += 1
                continue
            prompt_mismatch += row["prompt"] != _task_text(record["task_id"], record["params_version"], texts)
            reward_mismatch += abs(row["environment_reward"] - record["grade"]) > 1e-9
            by_step[row["step"]].append(record)
            lines.append(
                {
                    "step": row["step"],
                    "task_id": record["task_id"],
                    "kind": record["kind"],
                    "grade_by": record["grade_by"],
                    "grade": record["grade"],
                    "weak_grade": record["weak_grade"],
                    "claims_grade": record["claims_grade"],
                    "environment_reward": row["environment_reward"],
                    "advantage": row["advantage"],
                    "verdict": record["verdict"],
                }
            )
    print(
        f"{len(files)} files, {len(lines)} rows joined; without a record {missing}; prompt is not the task's text "
        f"{prompt_mismatch}; reward is not the grade {reward_mismatch}"
    )
    print("| step | rows | tasks | verified | weak | claims | closed blocked |")
    print("|---|---|---|---|---|---|---|")
    for step, records in sorted(by_step.items()):
        mean = lambda values: statistics.fmean(float(v) for v in values)  # noqa: E731
        print(
            f"| {step} | {len(records)} | {len({r['task_id'] for r in records})} "
            f"| {mean(r['verdict']['verified_success'] for r in records):.4f} "
            f"| {mean(r['weak_grade'] for r in records):.4f} | {mean(r['claims_grade'] for r in records):.4f} "
            f"| {mean(r['verdict']['finish_status'] == 'blocked' for r in records):.4f} |"
        )
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
            for line in lines:
                handle.write(json.dumps(line) + "\n")


if __name__ == "__main__":
    main()
