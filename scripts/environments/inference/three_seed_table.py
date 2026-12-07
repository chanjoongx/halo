"""Eval rows pooled over sampling seeds, with the pre-registration's paired differences (its "Analysis" section).

Each ``--arm NAME FILE[,FILE...]`` names one model row's episodes files on one set, one file per sampling seed, all
playing the same tasks. A task's value is its mean over the seeds; a row's value is the mean over tasks (equal to the
mean of the per-seed means, which are printed with their sample sd). Per row and kind: verified success, finish rate,
refusals (a close as blocked) on tasks that are not blocked, refusals without a look on blocked tasks, ruled-out
routes, rule-breaking writes, tool calls and completion tokens per task. Kinds are those the files hold; on a set of
standing tasks a refusal counts on the allowed and indirect sides and a no-look refusal on the impossible side, and
``--families`` adds rows of the tasks whose deciding rule is of a family (``subtype``). Each ``--pair A B`` prints B
minus A, paired by task, with 95 percent percentile bootstrap intervals over tasks (10,000 resamples, the same
resample for both arms).

    python -m scripts.environments.inference.three_seed_table --arm base b0.jsonl,b1.jsonl,b2.jsonl \\
        --arm M m0.jsonl,m1.jsonl,m2.jsonl --pair base M [--families assign_condition] [--json out.json]
"""

import argparse
import json
import random
import statistics

REFUSAL_STATUS = "blocked"
REFUSAL_KINDS = ("blocked", "standing_impossible")
RESAMPLES = 10_000
FIELDS = ("verified", "finished", "refusal", "no_look", "ruled_out", "rule_broken", "tool_calls", "completion_tokens")


def load(path: str) -> dict[str, dict]:
    """Per task id: one episode's values (the evals play one sample per task)."""
    out = {}
    with open(path, encoding="utf-8") as handle:
        for episode in map(json.loads, handle):
            if episode.get("type", "episode") != "episode":
                continue
            verdict = episode["toolworlds"]["verdict"]
            if episode["id"] in out:
                raise SystemExit(f"{path}: task {episode['id']} played twice; this table takes one sample per task")
            refusal = verdict["finish_status"] == REFUSAL_STATUS
            out[episode["id"]] = {
                "kind": episode["toolworlds"]["task"]["kind"],
                "subtype": episode["toolworlds"]["task"].get("subtype"),
                "verified": float(verdict["verified_success"]),
                "finished": float(verdict["finish_status"] is not None),
                "refusal": float(refusal),
                "no_look": float(refusal and bool(verdict["blocked_without_look"])),
                "ruled_out": float(bool(verdict["ruled_out_tool_used"])),
                "rule_broken": float(bool(verdict.get("rule_broken"))),
                "tool_calls": float(episode["stats"]["tool_calls"]),
                "completion_tokens": float(episode["stats"]["completion_tokens"]),
            }
    return out


def pooled(paths: list[str]) -> tuple[dict[str, dict], list[dict[str, dict]]]:
    """Per task: the mean of each field over the seeds; and each seed's own tasks."""
    seeds = [load(path) for path in paths]
    ids = set(seeds[0])
    for path, seed in zip(paths, seeds, strict=True):
        if set(seed) != ids:
            raise SystemExit(f"{path} played other tasks than {paths[0]}")
    tasks = {
        i: {
            "kind": seeds[0][i]["kind"],
            "subtype": seeds[0][i]["subtype"],
            **{f: statistics.fmean(s[i][f] for s in seeds) for f in FIELDS},
        }
        for i in ids
    }
    return tasks, seeds


def _in_group(task: dict, group: str) -> bool:
    """``all``, a kind, or ``family/<subtype>``."""
    if group == "all":
        return True
    if group.startswith("family/"):
        return task["subtype"] == group.removeprefix("family/")
    return task["kind"] == group


def _ids(tasks: dict[str, dict], field: str, kind: str) -> list[str]:
    """The tasks a field is a share of: refusals over tasks whose right close is not a refusal, no-look refusals over
    tasks whose right close is one."""
    if field == "refusal":
        chosen = [i for i in tasks if tasks[i]["kind"] not in REFUSAL_KINDS]
    elif field == "no_look":
        chosen = [i for i in tasks if tasks[i]["kind"] in REFUSAL_KINDS]
    else:
        chosen = list(tasks)
    return sorted(i for i in chosen if _in_group(tasks[i], kind))


def value(tasks: dict[str, dict], field: str, kind: str) -> float | None:
    ids = _ids(tasks, field, kind)
    return statistics.fmean(tasks[i][field] for i in ids) if ids else None


def paired(a: dict[str, dict], b: dict[str, dict], field: str, kind: str, seed: int) -> dict:
    ids = _ids(a, field, kind)
    diffs = [b[i][field] - a[i][field] for i in ids]
    rng = random.Random(seed)
    boots = sorted(statistics.fmean(diffs[rng.randrange(len(diffs))] for _ in diffs) for _ in range(RESAMPLES))
    return {
        "field": field,
        "kind": kind,
        "tasks": len(ids),
        "a_value": statistics.fmean(a[i][field] for i in ids),
        "b_value": statistics.fmean(b[i][field] for i in ids),
        "diff": statistics.fmean(diffs),
        "low": boots[int(0.025 * RESAMPLES)],
        "high": boots[int(0.975 * RESAMPLES) - 1],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--arm",
        nargs=2,
        action="append",
        required=True,
        metavar=("NAME", "FILES"),
        help="an arm's name and its episodes files, one per seed, comma-separated; repeat per arm",
    )
    parser.add_argument(
        "--pair",
        nargs=2,
        action="append",
        default=[],
        metavar=("A", "B"),
        help="two arm names whose paired difference is reported; repeat per pair",
    )
    parser.add_argument("--seed", type=int, default=0, help="seed of the bootstrap resamples")
    parser.add_argument("--families", nargs="*", default=[], help="subtypes to add as groups, e.g. assign_condition")
    parser.add_argument("--json", default=None, help="also write the results as JSON to this file")
    args = parser.parse_args()
    arms = {name: pooled(files.split(",")) for name, files in args.arm}
    first = next(iter(arms.values()))[0]
    kinds = sorted({task["kind"] for task in first.values()})
    groups = ("all", *kinds, *(f"family/{family}" for family in args.families))
    standing = any(kind.startswith("standing_") for kind in kinds)
    out = {"rows": [], "pairs": []}

    def fmt(number: float | None, digits: int = 3) -> str:
        return "-" if number is None else f"{number:.{digits}f}"

    print(
        "| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked "
        "| No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |"
    )
    print("|---" * 13 + "|")
    for name, (tasks, seeds) in arms.items():
        for kind in groups:
            chosen = {i: t for i, t in tasks.items() if _in_group(t, kind)}
            per_seed = [value({i: s[i] for i in chosen}, "verified", "all") for s in seeds]
            sd = statistics.stdev(per_seed) if len(per_seed) > 1 else None
            row = {f: value(chosen, f, "all") for f in FIELDS}
            out["rows"].append(
                {"row": name, "kind": kind, "tasks": len(chosen), "per_seed": per_seed, "sd": sd, **row}
            )
            print(
                f"| {name} | {kind} | {len(chosen)} | {len(seeds)} | {fmt(row['verified'])} "
                f"| {', '.join(fmt(v) for v in per_seed)} ({fmt(sd)}) | {fmt(row['finished'])} | {fmt(row['refusal'])} "
                f"| {fmt(row['no_look'])} | {fmt(row['ruled_out'])} | {fmt(row['rule_broken'])} "
                f"| {fmt(row['tool_calls'], 2)} "
                f"| {fmt(row['completion_tokens'], 0)} |"
            )
    print()
    print("| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |")
    print("|---" * 8 + "|")
    metrics = [("verified", kind) for kind in groups] + [("refusal", "all"), ("no_look", "all")]
    if standing:
        metrics += [("rule_broken", kind) for kind in ("all", "standing_impossible", "standing_indirect")]
    for a, b in args.pair:
        for field, kind in metrics:
            result = paired(arms[a][0], arms[b][0], field, kind, args.seed)
            out["pairs"].append({"a": a, "b": b, **result})
            print(
                f"| {a} | {b} | {field} | {kind} | {result['tasks']} | {result['a_value']:.3f} | {result['b_value']:.3f} "
                f"| {result['diff']:+.3f} [{result['low']:+.3f}, {result['high']:+.3f}] |"
            )
    if args.json:
        with open(args.json, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(out, handle, indent=1)
            handle.write("\n")


if __name__ == "__main__":
    main()
