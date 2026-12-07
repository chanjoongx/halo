"""Two paired intervals the writeup's rubric reread (stage 13b, Part 8) found missing, computed the way the stages that
made the point estimates computed theirs; writes intervals.json beside this file.

    python -X utf8 competition/runs/13b-rubric/intervals.py <08 evals folder> <10 tau2 runs folder>

1. ``heldout``, share of episodes that used a ruled-out route, released adapter (M) minus base: per-task means over
   the three eval seeds, paired by task, 10,000 bootstrap resamples over tasks (three_seed_table, as Table 2's source).
2. tau2-bench airline, share of conversations that failed on a forbidden action, released adapter minus base: per-task
   means over the three trials, paired by task, the bootstrap of tau2_tables (as the tau2 table's intervals).
"""

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "competition" / "runs" / "10-tau2"))
from tau2_tables import bootstrap, failure_class, load  # noqa: E402

from scripts.environments.inference.three_seed_table import paired, pooled  # noqa: E402

SEEDS = [f"heldout-s{s}.jsonl" for s in (0, 1, 2)]
BASE, RELEASED = "08-base-20261204T165436Z", "08-m-c40-20261204T191432Z"


def ruled_out(evals: Path) -> dict:
    base, _ = pooled([str(evals / BASE / name) for name in SEEDS])
    released, _ = pooled([str(evals / RELEASED / name) for name in SEEDS])
    return {"a": "base", "b": "M", "runs": [BASE, RELEASED]} | paired(base, released, "ruled_out", "all", 0)


def forbidden(tau2: Path) -> dict:
    shares, counts = {}, {}
    for model in ("base", "ours"):
        sims = load(str(tau2 / f"{model}-airline"), "airline", 3)
        per_task: dict[str, list[float]] = {}
        for sim in sims:
            hit = sim["reward_info"]["reward"] < 1.0 and failure_class(sim, "airline") == "forbidden action"
            per_task.setdefault(sim["task_id"], []).append(float(hit))
        shares[model] = {task: statistics.fmean(values) for task, values in per_task.items()}
        counts[model] = {"conversations": len(sims), "forbidden": int(sum(sum(v) for v in per_task.values()))}
    tasks = sorted(shares["base"])
    if sorted(shares["ours"]) != tasks:
        raise SystemExit("base and ours played other airline tasks")
    diffs = [shares["ours"][t] - shares["base"][t] for t in tasks]
    low, high = bootstrap(diffs)
    return {
        "domain": "airline",
        "tasks": len(tasks),
        "counts": counts,
        "a_value": statistics.fmean(shares["base"].values()),
        "b_value": statistics.fmean(shares["ours"].values()),
        "diff": statistics.fmean(diffs),
        "low": low,
        "high": high,
    }


def main() -> None:
    evals, tau2 = Path(sys.argv[1]), Path(sys.argv[2])
    out = {
        "heldout_ruled_out_M_minus_base": ruled_out(evals),
        "tau2_airline_forbidden_ours_minus_base": forbidden(tau2),
    }
    (HERE / "intervals.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for name, result in out.items():
        sys.stdout.write(
            f"{name}: {result['a_value']:.3f} -> {result['b_value']:.3f}, "
            f"{result['diff']:+.3f} [{result['low']:+.3f}, {result['high']:+.3f}]\n"
        )


if __name__ == "__main__":
    main()
