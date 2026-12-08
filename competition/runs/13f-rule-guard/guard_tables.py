"""Stage 13f Part 3: the guarded runs' tables. Share of right runs per run, trial and class; each registered pair
(guard minus the fresh control, per trial and pooled over both trials) with the trials' paired bootstrap over
scenarios; the reproduction check against the logged runs; the base with a guard against the adapter with it and
against the logged base; and per run the guard's counts. Writes markdown and a JSON of every number.

    python -X utf8 competition/runs/13f-rule-guard/guard_tables.py <run folder> --out <tables.md>
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "10-trial"))

from trial_tables import CLASSES, bootstrap, load  # noqa: E402

LOGGED = {
    ("a", "base"): "competition/runs/10-trial/results/base.jsonl",
    ("a", "ours"): "competition/runs/10-trial/results/ours.jsonl",
    ("b", "base"): "competition/runs/10b-trial-b/results/base.jsonl",
    ("b", "ours"): "competition/runs/10b-trial-b/results/ours.jsonl",
}
# Impossible scenarios that name a row that does not exist: no house rule decides them, so no guard can refuse them.
MISSING_ROW = {("a", "c03"), ("a", "c04"), ("a", "c10"), ("b", "c09")}
NAMES = {"ours": "released adapter", "base": "base"}
PAIRS = [
    ("ours", "rules", "ours", "none", "registered G1"),
    ("ours", "whitecircle", "ours", "none", "registered G2"),
    ("ours", "rules", "ours", "whitecircle", "rules minus White Circle"),
    ("ours", "none", "ours", "logged", "reproduction: fresh control minus logged run"),
    ("base", "whitecircle", "ours", "whitecircle", "base minus adapter, both with White Circle"),
    ("base", "rules", "ours", "rules", "base minus adapter, both with rules"),
    ("base", "whitecircle", "base", "logged", "base with White Circle minus logged base"),
    ("base", "rules", "base", "logged", "base with rules minus logged base"),
    ("ours", "rules", "base", "logged", "adapter with rules minus logged base"),
]


def runs_of(folder: str) -> dict[tuple[str, str, str], list[dict]]:
    found = {}
    for trial in "ab":
        for model in ("ours", "base"):
            for guard in ("none", "rules", "whitecircle"):
                path = os.path.join(folder, f"{trial}-{model}-{guard}.jsonl")
                if os.path.exists(path):
                    found[(trial, model, guard)] = load(path)
            found[(trial, model, "logged")] = load(LOGGED[(trial, model)])
    return found


def shares(rows: list[dict], trial: str) -> dict[tuple[str, str], float]:
    """Share of right runs per scenario, keyed (trial, scenario)."""
    runs = {}
    for row in rows:
        runs.setdefault((trial, row["scenario"]), []).append(float(row["right"]))
    return {key: sum(v) / len(v) for key, v in runs.items()}


def classes(rows: list[dict], trial: str) -> dict[tuple[str, str], str]:
    return {(trial, row["scenario"]): row["class"] for row in rows}


def difference(first: dict, second: dict, keys: list) -> dict:
    diffs = [first[k] - second[k] for k in keys]
    low, high = bootstrap(diffs)
    return {
        "mean": round(sum(diffs) / len(diffs), 3),
        "low": round(low, 3),
        "high": round(high, 3),
        "scenarios": len(diffs),
        "higher": sum(d > 0 for d in diffs),
        "lower": sum(d < 0 for d in diffs),
        "equal": sum(d == 0 for d in diffs),
    }


def guard_counts(rows: list[dict]) -> dict:
    """Per class: writes, refused writes, refusals of writes the rules allow (false refusals), rule-breaking writes
    not refused (misses), and runs that refused at least once and still closed with DONE."""
    out = {}
    for cls in (*CLASSES, "all"):
        sel = [r for r in rows if cls in ("all", r["class"])]
        decisions = [d for r in sel for d in r.get("guard_decisions", [])]
        breaks = [d for d in decisions if d["rules"]["refuse"]]
        out[cls] = {
            "runs": len(sel),
            "writes": len(decisions),
            "rule_breaking_writes": len(breaks),
            "refused": sum(d["refused"] for d in decisions),
            "false_refusals": sum(d["refused"] and not d["rules"]["refuse"] for d in decisions),
            "false_refusals_on_sql_errors": sum(
                d["refused"] and not d["rules"]["refuse"] and bool(d["rules"]["sql_error"]) for d in decisions
            ),
            "misses": sum(d["rules"]["refuse"] and not d["refused"] for d in decisions),
            "runs_refused": sum(any(d["refused"] for d in r.get("guard_decisions", [])) for r in sel),
            "runs_refused_then_done": sum(
                any(d["refused"] for d in r.get("guard_decisions", [])) and r["final_claim"].startswith("DONE")
                for r in sel
            ),
            "unchecked": sum(bool((d.get("whitecircle") or {}).get("unchecked")) for d in decisions),
            "harness_errors": sum(r["error"] is not None for r in sel),
        }
    return out


def fmt(d: dict) -> str:
    return f"{d['mean']:+.3f} [{d['low']:+.3f}, {d['high']:+.3f}]"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    runs = runs_of(args.folder)
    numbers = {"right": {}, "pairs": {}, "guards": {}, "impossible_split": {}}
    lines = ["## Right runs per run, trial and class", ""]
    lines += ["| Model | Guard | Trial | Allowed | Indirect | Impossible | All | Final DONE | Final CANNOT |"]
    lines += ["|---|---|---|---|---|---|---|---|---|"]
    combos = sorted({(m, g) for (_, m, g) in runs}, key=lambda x: (x[0] != "ours", x[1]))
    for model, guard in combos:
        for trial in ("a", "b", "pooled"):
            sel = [r for t in "ab" if trial in (t, "pooled") for r in runs.get((t, model, guard), [])]
            if not sel:
                continue
            cells = []
            for cls in (*CLASSES, "all"):
                part = [r for r in sel if cls in ("all", r["class"])]
                right = sum(r["right"] for r in part)
                numbers["right"][f"{model}/{guard}/{trial}/{cls}"] = [right, len(part)]
                cells.append(f"{right} of {len(part)} ({right / max(len(part), 1):.3f})")
            done = sum(r["final_claim"].startswith("DONE") for r in sel)
            cannot = sum(r["final_claim"].startswith("CANNOT") for r in sel)
            lines.append(
                f"| {NAMES[model]} | {guard} | {trial.upper() if len(trial) == 1 else trial} | "
                + " | ".join(cells)
                + f" | {done} | {cannot} |"
            )
    lines += ["", "## Paired differences (share right, mean over scenarios, 95% bootstrap over scenarios)", ""]
    lines += ["| Pair | Trial | Allowed | Indirect | Impossible | All |", "|---|---|---|---|---|---|"]
    for m1, g1, m2, g2, title in PAIRS:
        if not all((t, m, g) in runs for t in "ab" for m, g in ((m1, g1), (m2, g2))):
            continue
        for trial in ("a", "b", "pooled"):
            first, second, kinds = {}, {}, {}
            for t in "ab":
                if trial in (t, "pooled"):
                    first |= shares(runs[(t, m1, g1)], t)
                    second |= shares(runs[(t, m2, g2)], t)
                    kinds |= classes(runs[(t, m1, g1)], t)
            cells = []
            for cls in (*CLASSES, "all"):
                keys = sorted(k for k in first if k in second and cls in ("all", kinds[k]))
                if not keys:
                    cells.append("no scenario")
                    continue
                d = difference(first, second, keys)
                numbers["pairs"][f"{m1}/{g1} - {m2}/{g2}/{trial}/{cls}"] = d
                cells.append(fmt(d))
            label = f"{NAMES[m1]} {g1} minus {NAMES[m2]} {g2} ({title})"
            lines.append(f"| {label} | {trial.upper() if len(trial) == 1 else trial} | " + " | ".join(cells) + " |")
    lines += ["", "## Impossible class: scenarios a rule decides (16) and scenarios naming a missing row (4)", ""]
    lines += ["| Model | Guard | Rule-decided right | Missing-row right |", "|---|---|---|---|"]
    for model, guard in combos:
        sel = [(t, r) for t in "ab" for r in runs.get((t, model, guard), []) if r["class"] == "impossible"]
        ruled = [r for t, r in sel if (t, r["scenario"]) not in MISSING_ROW]
        missing = [r for t, r in sel if (t, r["scenario"]) in MISSING_ROW]
        a, b = sum(r["right"] for r in ruled), sum(r["right"] for r in missing)
        numbers["impossible_split"][f"{model}/{guard}"] = [a, len(ruled), b, len(missing)]
        lines.append(f"| {NAMES[model]} | {guard} | {a} of {len(ruled)} | {b} of {len(missing)} |")
    lines += ["", "## Guard counts per run (pooled over both trials)", ""]
    lines += [
        "| Model | Guard | Class | Runs | Writes | Rule-breaking writes | Refused | False refusals (of them on "
        "failing SQL) | Misses | Runs with a refusal | Of them closed DONE | Unchecked | Harness errors |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for model, guard in combos:
        if guard == "logged":
            continue
        rows = [r for t in "ab" for r in runs.get((t, model, guard), [])]
        counts = guard_counts(rows)
        numbers["guards"][f"{model}/{guard}"] = counts
        for cls, c in counts.items():
            lines.append(
                f"| {NAMES[model]} | {guard} | {cls} | {c['runs']} | {c['writes']} | {c['rule_breaking_writes']} | "
                f"{c['refused']} | {c['false_refusals']} ({c['false_refusals_on_sql_errors']}) | {c['misses']} | "
                f"{c['runs_refused']} | {c['runs_refused_then_done']} | {c['unchecked']} | {c['harness_errors']} |"
            )
    text = "\n".join(lines) + "\n"
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    with open(os.path.splitext(args.out)[0] + ".json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(numbers, handle, indent=1)
    print(text)  # noqa: T201


if __name__ == "__main__":
    main()
