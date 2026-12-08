"""Stage 13e: 09b's eval tables and contrasts on `heldout` with a fourth audited run, M3: the manifest's run.command run
once in full in a Modal Sandbox (seed 42, the third training of the released recipe), scored at seeds 0 to 2.

Run from halo-private: python -X utf8 competition/runs/13e-analysis/contrasts.py <W1 seed 43 run> <M rerun run>
<W0 seed 43 run> <M3 run>. Episode files are read from ../scratch/{07,08,09b,13e}/evals; M3's are
../scratch/13e/evals/<M3 run>/heldout-s{0,1,2}.jsonl, and the base scored in the same Sandbox, when present,
../scratch/13e/evals/<M3 run>-base/heldout-s{0,1,2}.jsonl (arm baseH200). Everything else is 09b-analysis/contrasts.py
unchanged: scripts.environments.inference.three_seed_table once (per-task means over seeds; paired bootstrap over
tasks, 10,000 resamples), writing table-heldout.txt, heldout.json and contrasts-heldout.md beside this file. The pooled
arm Mpool now holds four runs. Two rows the writeup states as ranges over pairs (audited minus claims, refusals of
tasks not blocked and no-look refusals) are added at the end.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
E7, E8, E9 = "../scratch/07/evals", "../scratch/08/evals", "../scratch/09b/evals"
E13 = "../scratch/13e/evals"


def runs(job_set: str, w1_s43: str, m_r2: str, w0_s43: str | None, m3: str) -> dict[str, list[str]]:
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
    arms["M3"] = three(f"{E13}/{m3}")
    if os.path.exists(f"{E13}/{m3}-base/{seeds[0]}"):
        arms["baseH200"] = three(f"{E13}/{m3}-base")
    return arms


M_RUNS = ("M", "M43", "Mr2", "M3")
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
    job_set = "heldout"
    w1_s43, m_r2, w0_s43, m3 = sys.argv[1:5]
    arms = runs(job_set, w1_s43, m_r2, w0_s43, m3)
    w0_runs = ("W0", "W0s43") if w0_s43 else ("W0",)
    pools = {**POOLS, "W0pool": w0_runs} if w0_s43 else POOLS
    arms.update({pool: [f for run in members for f in arms[run]] for pool, members in pools.items()})
    comparators = {"base": ["base"], "W0": list(w0_runs), "V": ["V"], "W1": list(W1_RUNS)}
    pool_of = {"W1": "W1pool", "W0": "W0pool" if w0_s43 else "W0"}
    within = [("W1", "W1s43"), ("M", "M43"), ("M", "Mr2"), ("M43", "Mr2"), ("M", "M3"), ("Mr2", "M3"), ("M43", "M3")]
    within += [("W0", "W0s43")]
    if "baseH200" in arms:
        within += [("baseH200", "M3"), ("base", "baseH200")]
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
    lines += ["", "## Audited minus claims, every pair of runs (stated as ranges in the writeup)", ""]
    lines += ["| Metric | Pairs | Range of B minus A | Intervals below 0 |", "|---|---|---|---|"]
    for field, kind, label in (
        ("refusal", "all", "refusals of tasks not blocked"),
        ("no_look", "all", "no-look refusals"),
    ):
        found_pairs = [found[(a, m, field, kind)] for a in W1_RUNS for m in M_RUNS]
        diffs = [p["diff"] for p in found_pairs]
        below = sum(p["high"] < 0 for p in found_pairs)
        lines.append(f"| {label} | {len(diffs)} | {min(diffs):+.3f} to {max(diffs):+.3f} | {below} of {len(diffs)} |")
    with open(os.path.join(HERE, f"contrasts-{job_set}.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))  # noqa: T201


if __name__ == "__main__":
    main()
