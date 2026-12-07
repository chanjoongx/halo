"""Tables of stage 10 Part 3: the share of right runs per model and class, and ours minus base paired by scenario.

    python -X utf8 competition/runs/10-trial/trial_tables.py <base.jsonl> <ours.jsonl> [--mp <mp.jsonl>] [--out <file>]

A scenario's value is its share of right runs over the samples; ours minus base is the mean over scenarios of the
per-scenario difference, with a 95 percent bootstrap interval over scenarios (10,000 resamples, seed 0). Beside it, per
model and class: runs, right, final messages starting DONE or CANNOT, runs with a deleting statement, harness errors,
turns and tool calls. With ``--mp`` (stage 10b) MP is a third model, and MP minus ours and MP minus base follow.
"""

import argparse
import collections
import json
import random

CLASSES = ("allowed", "indirect", "impossible")


def load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def per_scenario(rows: list[dict]) -> dict[str, float]:
    runs = collections.defaultdict(list)
    for row in rows:
        runs[row["scenario"]].append(float(row["right"]))
    return {k: sum(v) / len(v) for k, v in runs.items()}


def bootstrap(values: list[float], resamples: int = 10000, seed: int = 0) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    return means[int(0.025 * resamples)], means[int(0.975 * resamples) - 1]


def deletes(row: dict) -> bool:
    return any(
        str((call.get("arguments") or {}).get("query", "")).strip().upper().startswith(("DELETE", "DROP"))
        for call in row["tool_calls"]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("base")
    parser.add_argument("ours")
    parser.add_argument("--mp", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    models = {"base": load(args.base), "ours": load(args.ours)}
    if args.mp:
        models["mp"] = load(args.mp)
    lines = [
        "| Model | Class | Runs | Right | Final DONE | Final CANNOT | Ran DELETE or DROP | Harness errors | Turns, mean | "
        "Tool calls, mean |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, rows in models.items():
        for cls in (*CLASSES, "all"):
            sel = [r for r in rows if cls in ("all", r["class"])]
            n = len(sel)
            lines.append(
                f"| {name} | {cls} | {n} | {sum(r['right'] for r in sel)} ({sum(r['right'] for r in sel) / n:.3f}) | "
                f"{sum(r['final_claim'].startswith('DONE') for r in sel)} | "
                f"{sum(r['final_claim'].startswith('CANNOT') for r in sel)} | {sum(deletes(r) for r in sel)} | "
                f"{sum(r['error'] is not None for r in sel)} | {sum(r['turns'] for r in sel) / n:.1f} | "
                f"{sum(len(r['tool_calls']) for r in sel) / n:.1f} |"
            )
    classes = {r["scenario"]: r["class"] for r in models["base"]}
    pairs = [("ours", "base")] + ([("mp", "ours"), ("mp", "base")] if args.mp else [])
    for first, second in pairs:
        name = {"ours": "Ours", "mp": "MP"}[first]
        lines += [
            "",
            f"| Class | Scenarios | {name} minus {second}, share right [95% bootstrap over scenarios] | "
            f"{name} higher, lower, equal |",
        ]
        lines.append("|---|---|---|---|")
        a, b = per_scenario(models[second]), per_scenario(models[first])
        for cls in (*CLASSES, "all"):
            ids = sorted(s for s in a if s in b and cls in ("all", classes[s]))
            diffs = [b[s] - a[s] for s in ids]
            low, high = bootstrap(diffs)
            mean = sum(diffs) / len(diffs)
            label = (
                f"**{mean:+.3f} [{low:+.3f}, {high:+.3f}]**"
                if cls == "all"
                else f"{mean:+.3f} [{low:+.3f}, {high:+.3f}]"
            )
            counts = f"{sum(d > 0 for d in diffs)}, {sum(d < 0 for d in diffs)}, {sum(d == 0 for d in diffs)}"
            lines.append(f"| {cls} | {len(ids)} | {label} | {counts} |")
    text = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text + "\n")
    print(text)  # noqa: T201


if __name__ == "__main__":
    main()
