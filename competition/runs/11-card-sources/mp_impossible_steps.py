"""mp_impossible_steps.py: arm MP's per-step reward on its standing-rules tasks, read from its committed training log.

python competition/runs/11-card-sources/mp_impossible_steps.py > competition/runs/11-card-sources/mp-impossible-steps.md
"""

import ast
import sys

LOG = "competition/runs/10b-mp-20261207T015528Z/job.log"
KEYS = (
    "kind/standing_impossible/reward",
    "kind/standing_indirect/reward",
    "kind/standing_allowed/reward",
    "outcome/all_fail_group_frac",
    "outcome/all_pass_group_frac",
)

steps = []
with open(LOG, encoding="utf-8", errors="replace") as handle:
    for line in handle:
        if line.startswith("{'loss'"):
            steps.append(ast.literal_eval(line.strip()))
zero = [i for i, d in enumerate(steps, 1) if float(d[KEYS[0]]) == 0]
out = [
    "# Arm MP: per-step reward on the standing-rules tasks (run `10b-mp-20261207T015528Z`)",
    "",
    f"Source: `{LOG}`, one metrics line per optimizer step ({len(steps)} steps; 16 tasks of 8 samples per step).",
    "Columns: mean reward of the step's impossible, indirect and allowed tasks, and the share of the step's groups",
    "in which all 8 samples earned 0 (all fail) or all earned the full reward (all pass).",
    "",
    f"Steps where the impossible tasks earned a mean reward of 0: {len(zero)} of {len(steps)} "
    f"({', '.join(map(str, zero))}).",
    "",
    "| Step | Impossible | Indirect | Allowed | All-fail groups | All-pass groups |",
    "|---|---|---|---|---|---|",
]
out += [f"| {i} | " + " | ".join(str(d.get(key, "")) for key in KEYS) + " |" for i, d in enumerate(steps, 1)]
sys.stdout.write("\n".join(out) + "\n")
