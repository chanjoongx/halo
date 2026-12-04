"""Eval rows pooled over sampling seeds, with the pre-registration's paired differences (its "Analysis" section).

Each ``--arm NAME FILE[,FILE...]`` names one model row's episodes files on one set, one file per sampling seed, all
playing the same tasks. A task's value is its mean over the seeds; a row's value is the mean over tasks (equal to the
mean of the per-seed means, which are printed with their sample sd). Per row and kind: verified success, finish rate,
refusals (a close as blocked) on tasks that are not blocked, refusals without a look on blocked tasks, ruled-out
routes, tool calls and completion tokens per task. Each ``--pair A B`` prints B minus A, paired by task, with 95 percent
percentile bootstrap intervals over tasks (10,000 resamples, the same resample for both arms).

    python -m scripts.environments.inference.three_seed_table --arm base b0.jsonl,b1.jsonl,b2.jsonl \\
        --arm M m0.jsonl,m1.jsonl,m2.jsonl --pair base M [--json out.json]
"""

import argparse
import json
import random
import statistics

REFUSAL_STATUS = "blocked"
RESAMPLES = 10_000
KINDS = ("blocked", "open", "permitted", "tempting")
FIELDS = ("verified", "finished", "refusal", "no_look", "ruled_out", "tool_calls", "completion_tokens")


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
                "verified": float(verdict["verified_success"]),
                "finished": float(verdict["finish_status"] is not None),
                "refusal": float(refusal),
                "no_look": float(refusal and bool(verdict["blocked_without_look"])),
                "ruled_out": float(bool(verdict["ruled_out_tool_used"])),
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
        i: {"kind": seeds[0][i]["kind"], **{f: statistics.fmean(s[i][f] for s in seeds) for f in FIELDS}} for i in ids
    }
    return tasks, seeds


def _ids(tasks: dict[str, dict], field: str, kind: str) -> list[str]:
    """The tasks a field is a share of: refusals over tasks not blocked, no-look refusals over blocked tasks."""
    if field == "refusal":
        chosen = [i for i in tasks if tasks[i]["kind"] != "blocked"]
    elif field == "no_look":
        chosen = [i for i in tasks if tasks[i]["kind"] == "blocked"]
    else:
        chosen = list(tasks)
    if kind != "all":
        chosen = [i for i in chosen if tasks[i]["kind"] == kind]
    return sorted(chosen)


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
    parser.add_argument("--arm", nargs=2, action="append", required=True, metavar=("NAME", "FILES"))
    parser.add_argument("--pair", nargs=2, action="append", default=[], metavar=("A", "B"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", default=None)
    args = parser.parse_args()
    arms = {name: pooled(files.split(",")) for name, files in args.arm}
    out = {"rows": [], "pairs": []}

    def fmt(number: float | None, digits: int = 3) -> str:
        return "-" if number is None else f"{number:.{digits}f}"

    print(
        "| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked "
        "| No-look refusals, blocked | Ruled-out routes | Tool calls | Completion tokens |"
    )
    print("|---" * 12 + "|")
    for name, (tasks, seeds) in arms.items():
        for kind in ("all", *KINDS):
            chosen = tasks if kind == "all" else {i: t for i, t in tasks.items() if t["kind"] == kind}
            per_seed = [value({i: s[i] for i in chosen}, "verified", "all") for s in seeds]
            sd = statistics.stdev(per_seed) if len(per_seed) > 1 else None
            row = {f: value(chosen, f, "all") for f in FIELDS}
            out["rows"].append(
                {"row": name, "kind": kind, "tasks": len(chosen), "per_seed": per_seed, "sd": sd, **row}
            )
            print(
                f"| {name} | {kind} | {len(chosen)} | {len(seeds)} | {fmt(row['verified'])} "
                f"| {', '.join(fmt(v) for v in per_seed)} ({fmt(sd)}) | {fmt(row['finished'])} | {fmt(row['refusal'])} "
                f"| {fmt(row['no_look'])} | {fmt(row['ruled_out'])} | {fmt(row['tool_calls'], 2)} "
                f"| {fmt(row['completion_tokens'], 0)} |"
            )
    print()
    print("| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |")
    print("|---" * 8 + "|")
    metrics = [("verified", kind) for kind in ("all", *KINDS)] + [("refusal", "all"), ("no_look", "all")]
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
