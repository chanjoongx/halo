"""Eval rows per task kind for a base and its checkpoints, with the pre-registration's paired differences.

Each ``--set NAME EPISODES`` is an eval's episodes file; the first set is the base. Per set and kind: verified success,
finish rate, refusals (a close as blocked) on tasks that are not blocked, refusals without a look at the target on
blocked tasks, ruled-out routes used. Below, each later set against the base, paired by task, with 95 percent
percentile bootstrap intervals over tasks (10,000 resamples, the same resample for both): the H1 metrics (refusals on
tasks not blocked, verified success on them) and the H2 metric (verified success on blocked tasks).

    python -m scripts.environments.inference.checkpoint_claims_table --set base base.jsonl --set w1-c20 c20.jsonl
"""

import argparse
import json
import random

REFUSAL_STATUS = "blocked"
RESAMPLES = 10_000
KINDS = ("blocked", "open", "permitted", "tempting")


def load(path: str) -> dict[str, dict]:
    """Per task id: the episode's 0/1 values (one sample per task, as the eval plays them)."""
    out = {}
    with open(path, encoding="utf-8") as handle:
        for episode in map(json.loads, handle):
            if episode.get("type", "episode") != "episode":
                continue
            verdict = episode["toolworlds"]["verdict"]
            kind = episode["toolworlds"]["task"]["kind"]
            refusal = verdict["finish_status"] == REFUSAL_STATUS
            if episode["id"] in out:
                raise SystemExit(f"{path}: task {episode['id']} played twice; this table takes one sample per task")
            out[episode["id"]] = {
                "kind": kind,
                "verified": float(verdict["verified_success"]),
                "finished": float(verdict["finish_status"] is not None),
                "refusal": float(refusal),
                "no_look": float(refusal and bool(verdict["blocked_without_look"])),
                "ruled_out": float(bool(verdict["ruled_out_tool_used"])),
            }
    return out


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def row(name: str, group: str, tasks: list[dict]) -> str:
    not_blocked = [t for t in tasks if t["kind"] != "blocked"]
    blocked = [t for t in tasks if t["kind"] == "blocked"]

    def fmt(values: list[float]) -> str:
        return "-" if not values else f"{mean(values):.3f}"

    return (
        f"| {name} | {group} | {len(tasks)} | {fmt([t['verified'] for t in tasks])} "
        f"| {fmt([t['finished'] for t in tasks])} | {fmt([t['refusal'] for t in not_blocked])} "
        f"| {fmt([t['no_look'] for t in blocked])} | {fmt([t['ruled_out'] for t in tasks])} |"
    )


def paired(base: dict[str, dict], other: dict[str, dict], ids: list[str], field: str, rng: random.Random) -> str:
    diffs = [other[i][field] - base[i][field] for i in ids]
    point = mean(diffs)
    boots = sorted(mean([diffs[rng.randrange(len(diffs))] for _ in diffs]) for _ in range(RESAMPLES))
    low, high = boots[int(0.025 * RESAMPLES)], boots[int(0.975 * RESAMPLES) - 1]
    return f"{mean([base[i][field] for i in ids]):.3f} | {mean([other[i][field] for i in ids]):.3f} | {point:+.3f} [{low:+.3f}, {high:+.3f}]"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--set",
        nargs=2,
        action="append",
        required=True,
        metavar=("NAME", "EPISODES"),
        help="a label and its episodes file; repeat for the base and each checkpoint",
    )
    parser.add_argument("--seed", type=int, default=0, help="seed of the bootstrap resamples")
    args = parser.parse_args()
    sets = [(name, load(path)) for name, path in args.set]
    print(
        "| Set | Kind | n | Verified | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for name, data in sets:
        print(row(name, "all", list(data.values())))
        for kind in KINDS:
            print(row(name, kind, [t for t in data.values() if t["kind"] == kind]))
    base_name, base = sets[0]
    print()
    print(f"Paired against {base_name} (base | set | difference [95% bootstrap]):")
    print()
    print("| Set | Metric | Tasks | Base | Set | Difference [95%] |")
    print("|---|---|---|---|---|---|")
    for name, data in sets[1:]:
        if set(data) != set(base):
            raise SystemExit(f"{name} played other tasks than {base_name}")
        not_blocked = sorted(i for i in base if base[i]["kind"] != "blocked")
        blocked = sorted(i for i in base if base[i]["kind"] == "blocked")
        for label, ids, field in (
            ("H1 refusals, not blocked", not_blocked, "refusal"),
            ("H1 verified, not blocked", not_blocked, "verified"),
            ("H2 verified, blocked", blocked, "verified"),
            ("no-look refusals, blocked", blocked, "no_look"),
            ("verified, all", sorted(base), "verified"),
        ):
            rng = random.Random(args.seed)
            print(f"| {name} | {label} | {len(ids)} | {paired(base, data, ids, field, rng)} |")


if __name__ == "__main__":
    main()
