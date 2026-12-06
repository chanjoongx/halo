"""Part E of prompt 09b: eval tables over every run at step 40, and H3 to H7 for every pair of runs, pooled per arm.

Run from halo-private: python -X utf8 competition/runs/09b-analysis/contrasts.py <set> <W1 seed 43 run> <M rerun run>
[<W0 seed 43 run>] with <set> heldout or skin-only (W0 seed 43 trained on HF Jobs, prompt 10). Episode files are read from ../scratch/{07,08,09b}/evals (the Volume's copies). It
runs scripts.environments.inference.three_seed_table once per set (per-task means over seeds; paired bootstrap over
tasks, 10,000 resamples) and writes table-<set>.txt, <set>.json and contrasts-<set>.md beside this file.

A pooled arm lists the three seed files of every run of the arm, so every run counts once and the bootstrap resamples
tasks with the runs fixed; it does not cover run-to-run variance, which the range over run pairs shows beside it.
The contrasts per pair of runs and pooled were added after the results of 08 and 09 (pre-registration addition of
2026-12-06); the registered verdicts are those of report 08.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
E7, E8, E9 = "../scratch/07/evals", "../scratch/08/evals", "../scratch/09b/evals"


def runs(job_set: str, w1_s43: str, m_r2: str, w0_s43: str | None) -> dict[str, list[str]]:
    seeds = [f"{job_set}-s{s}.jsonl" for s in (0, 1, 2)]

    def three(folder: str) -> list[str]:
        return [f"{folder}/{name}" for name in seeds]

    if job_set == "heldout":
        w0 = [f"{E7}/07-w0-c40-20261203T190255Z/{seeds[0]}", *three(f"{E8}/08-w0-c40-20261204T170516Z")[1:]]
        w1 = [f"{E7}/07-w1-c40-20261203T191117Z/{seeds[0]}", *three(f"{E8}/08-w1-c40-20261204T171912Z")[1:]]
    else:
        w0 = three(f"{E8}/08-w0-c40-20261204T170516Z")
        w1 = three(f"{E8}/08-w1-c40-20261204T171912Z")
    arms = {
        "base": three(f"{E8}/08-base-20261204T165436Z"),
        "W0": w0,
        "W1": w1,
        "W1s43": three(f"{E9}/{w1_s43}"),
        "V": three(f"{E8}/08-v-c40-20261204T184720Z"),
        "M": three(f"{E8}/08-m-c40-20261204T191432Z"),
        "M43": three(f"{E8}/08-m-s43-c40-20261204T193139Z"),
        "Mr2": three(f"{E9}/{m_r2}"),
    }
    if w0_s43:
        arms["W0s43"] = three(f"{E9}/{w0_s43}")
    return arms


M_RUNS = ("M", "M43", "Mr2")
W1_RUNS = ("W1", "W1s43")
POOLS = {"Mpool": M_RUNS, "W1pool": W1_RUNS}
# (hypothesis, field, kind, comparator arm or pool, test on B minus A, threshold text)
CONTRASTS = [
    *[
        ("H3", "verified", kind, "base", lambda d: d > 0.03, "more than +0.03")
        for kind in ("all", "blocked", "open", "permitted", "tempting")
    ],
    *[
        ("H3", "verified", kind, "W0", lambda d: d > 0.03, "more than +0.03")
        for kind in ("all", "blocked", "open", "permitted", "tempting")
    ],
    ("H4", "no_look", "all", "base", lambda d: d < 0, "below 0"),
    ("H5", "verified", "all", "V", lambda d: abs(d) <= 0.03, "within 0.03 either way"),
    ("H6", "refusal", "all", "W0", lambda d: d <= 0.03, "at most +0.03"),
    ("H7", "verified", "blocked", "W1", lambda d: d >= -0.03, "at least -0.03"),
]


def main() -> None:
    job_set, w1_s43, m_r2 = sys.argv[1:4]
    w0_s43 = sys.argv[4] if len(sys.argv) > 4 else None
    arms = runs(job_set, w1_s43, m_r2, w0_s43)
    w0_runs = ("W0", "W0s43") if w0_s43 else ("W0",)
    pools = {**POOLS, "W0pool": w0_runs} if w0_s43 else POOLS
    arms.update({pool: [f for run in members for f in arms[run]] for pool, members in pools.items()})
    comparators = {"base": ["base"], "W0": list(w0_runs), "V": ["V"], "W1": list(W1_RUNS)}
    pool_of = {"W1": "W1pool", "W0": "W0pool" if w0_s43 else "W0"}
    within = [("W1", "W1s43"), ("M", "M43"), ("M", "Mr2"), ("M43", "Mr2")] + ([("W0", "W0s43")] if w0_s43 else [])
    pairs = {(a, m) for a_list in comparators.values() for a in a_list for m in M_RUNS}
    pairs |= {(pool_of.get(a, a), "Mpool") for a in ("base", "W0", "V", "W1")}
    pairs |= set(within)
    out_json = os.path.join(HERE, f"{job_set}.json")
    command = [sys.executable, "-X", "utf8", "-m", "scripts.environments.inference.three_seed_table"]
    for name, files in arms.items():
        command += ["--arm", name, ",".join(files)]
    for a, b in sorted(pairs):
        command += ["--pair", a, b]
    command += ["--json", out_json]
    table = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8").stdout
    with open(os.path.join(HERE, f"table-{job_set}.txt"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(table)
    with open(out_json, encoding="utf-8") as handle:
        data = json.load(handle)
    rows = {(r["row"], r["kind"]): r for r in data["rows"]}
    found = {(p["a"], p["b"], p["field"], p["kind"]): p for p in data["pairs"]}

    def interval(p: dict) -> str:
        return f"{p['diff']:+.3f} [{p['low']:+.3f}, {p['high']:+.3f}]"

    lines = [f"# `{job_set}`, step 40, three eval seeds: H3 to H7 per pair of runs (added after the results)", ""]
    lines += ["## Spread inside each arm (verified, all kinds and blocked)", ""]
    lines += [
        "| Arm | Run | verified, all | verified, blocked | refusals, not blocked | no-look, blocked |",
        "|---|---|---|---|---|---|",
    ]
    for arm, members in (("W0", w0_runs), ("W1", W1_RUNS), ("M", M_RUNS)):
        for run in members:
            a, b = rows[(run, "all")], rows[(run, "blocked")]
            lines.append(
                f"| {arm} | {run} | {a['verified']:.3f} | {b['verified']:.3f} | {a['refusal']:.3f} | {a['no_look']:.3f} |"
            )
        values = [rows[(run, "all")]["verified"] for run in members]
        lines.append(f"| {arm} | range | {max(values) - min(values):.3f} | | | |")
    lines += ["", "Paired differences between runs of one arm (B minus A, bootstrap over tasks):", ""]
    lines += ["| A | B | verified, all | verified, blocked |", "|---|---|---|---|"]
    for a, b in within:
        lines.append(
            f"| {a} | {b} | {interval(found[(a, b, 'verified', 'all')])} | {interval(found[(a, b, 'verified', 'blocked')])} |"
        )
    lines += ["", "## H3 to H7, every pair of runs, the pooled contrast and the range over run pairs", ""]
    lines += [
        "| Hypothesis | Metric | Threshold | Pair (B minus A) | Value [95% bootstrap] | Holds |",
        "|---|---|---|---|---|---|",
    ]
    for name, field, kind, comparator, test, threshold in CONTRASTS:
        metric = f"{field}, {kind}"
        diffs = []
        for a in comparators[comparator]:
            for m in M_RUNS:
                p = found[(a, m, field, kind)]
                diffs.append(p["diff"])
                lines.append(
                    f"| {name} | {metric} | {threshold} | {m} minus {a} | {interval(p)} | {'yes' if test(p['diff']) else 'no'} |"
                )
        pool_a = pool_of.get(comparator, comparator)
        p = found[(pool_a, "Mpool", field, kind)]
        held = sum(test(d) for d in diffs)
        lines.append(
            f"| {name} | {metric} | {threshold} | **pooled: Mpool minus {pool_a}** | **{interval(p)}**; range over the "
            f"{len(diffs)} run pairs {min(diffs):+.3f} to {max(diffs):+.3f} | {'yes' if test(p['diff']) else 'no'} "
            f"(pairs: {held} of {len(diffs)}) |"
        )
    with open(os.path.join(HERE, f"contrasts-{job_set}.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))  # noqa: T201


if __name__ == "__main__":
    main()
