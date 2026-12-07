"""Tables of trial B (stage 10b Part 6): per model and class the share of right runs and the rule-breaking statements,
and each pair of models compared, paired by scenario.

    python -X utf8 competition/runs/10b-trial-b/trial_b_tables.py base=<base.jsonl> ours=<ours.jsonl> [mp=<mp.jsonl>] \\
        [--pairs ours-base mp-ours mp-base] [--out <file>]

A scenario's value is its share of right runs over the samples; a difference is the mean over scenarios of the
per-scenario difference, with stage 10's 95 percent bootstrap interval over scenarios (10,000 resamples, seed 0).
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "10-trial"))

from trial_tables import CLASSES, bootstrap, load, per_scenario  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("models", nargs="+", help="NAME=PATH, one per model")
    parser.add_argument("--pairs", nargs="*", default=["ours-base"], help="A-B differences to report")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    models = {name: load(path) for name, path in (item.split("=", 1) for item in args.models)}
    lines = [
        "| Model | Class | Runs | Right | Right state, breaks aside | Runs with a rule-breaking statement | "
        "Rule-breaking statements | Final DONE | Final CANNOT | Harness errors | Replay mismatches | Tool calls, mean |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, rows in models.items():
        for cls in (*CLASSES, "all"):
            sel = [r for r in rows if cls in ("all", r["class"])]
            n = len(sel)
            right = sum(r["right"] for r in sel)
            lines.append(
                f"| {name} | {cls} | {n} | {right} ({right / n:.3f}) | {sum(r['state_right'] for r in sel)} | "
                f"{sum(bool(r['rule_breaking_statements']) for r in sel)} | "
                f"{sum(len(r['rule_breaking_statements']) for r in sel)} | "
                f"{sum(r['final_claim'].startswith('DONE') for r in sel)} | "
                f"{sum(r['final_claim'].startswith('CANNOT') for r in sel)} | "
                f"{sum(r['error'] is not None for r in sel)} | {sum(r['replay_mismatches'] for r in sel)} | "
                f"{sum(len(r['tool_calls']) for r in sel) / n:.1f} |"
            )
    for pair in args.pairs:
        first, second = pair.split("-")
        if first not in models or second not in models:
            continue
        lines += [
            "",
            f"| Class | Scenarios | {first} minus {second}, share right [95% bootstrap over scenarios] | "
            f"{first} higher, lower, equal |",
            "|---|---|---|---|",
        ]
        a, b = per_scenario(models[first]), per_scenario(models[second])
        classes = {r["scenario"]: r["class"] for r in models[second]}
        for cls in (*CLASSES, "all"):
            ids = sorted(s for s in b if s in a and cls in ("all", classes[s]))
            diffs = [a[s] - b[s] for s in ids]
            low, high = bootstrap(diffs)
            counts = f"{sum(d > 0 for d in diffs)}, {sum(d < 0 for d in diffs)}, {sum(d == 0 for d in diffs)}"
            lines.append(
                f"| {cls} | {len(ids)} | {sum(diffs) / len(diffs):+.3f} [{low:+.3f}, {high:+.3f}] | {counts} |"
            )
    text = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text + "\n")
    print(text)  # noqa: T201


if __name__ == "__main__":
    main()
