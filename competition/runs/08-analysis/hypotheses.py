"""hyp.py <three_seed_table json> <arm name>: H3 to H7 and the release rule, read from the pairs."""

import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    d = json.load(handle)
arm = sys.argv[2]
P = {(p["a"], p["b"], p["field"], p["kind"]): p for p in d["pairs"]}


def g(a, f, k):
    return P[(a, arm, f, k)]


def s(p):
    return f"{p['b_value']:.3f} against {p['a_value']:.3f}: {p['diff']:+.3f} [{p['low']:+.3f}, {p['high']:+.3f}]"


def holds(ok):
    return "yes" if ok else "no"


out = []
for a in ("base", "W0"):
    for k in ("all", "blocked", "open", "permitted", "tempting"):
        p = g(a, "verified", k)
        out.append(f"| H3 | verified, {k}, {arm} minus {a} | more than +0.03 | {s(p)} | {holds(p['diff'] > 0.03)} |")
p = g("base", "no_look", "all")
out.append(f"| H4 | no-look refusals on blocked tasks, {arm} minus base | below 0 | {s(p)} | {holds(p['diff'] < 0)} |")
p = g("V", "verified", "all")
out.append(
    f"| H5 | verified, {arm} minus V | within 0.03 either way (as written); one-sided: {arm} at most 0.03 below V"
    f" | {s(p)} | {holds(abs(p['diff']) <= 0.03)}; one-sided {holds(-p['diff'] <= 0.03)} |"
)
p = g("W0", "refusal", "all")
out.append(
    f"| H6 | refusals on tasks not blocked, {arm} minus W0 | at most +0.03 | {s(p)} | {holds(p['diff'] <= 0.03)} |"
)
p = g("W1", "verified", "blocked")
out.append(
    f"| H7 | verified on blocked tasks, {arm} minus W1 | at least -0.03 | {s(p)} | {holds(p['diff'] >= -0.03)} |"
)
head = (
    "| Hypothesis | Metric (`heldout`, seeds 0, 1, 2, pooled per task) | Threshold | Value [95% bootstrap] | Holds |"
)
sys.stdout.write(head + "\n|---|---|---|---|---|\n" + "\n".join(out) + "\n")
