"""Tables of stage 10 Part 1 (tau2-bench, text-v1, English): per model and domain, and ours minus base paired by task.

    python -X utf8 competition/runs/10-tau2/tau2_tables.py <runs dir> [<runs dir> ...] [--trials K] [--out <file>] \\
        [--models base ours mp] [--pairs ours-base mp-base mp-ours]

<runs dir> holds base-<domain> and ours-<domain>, each a tau2 output folder (en-<domain>/results.json); with several,
a model's folder is taken from the first that has it. ``--models`` and ``--pairs`` (A-B: A minus B) default to stage
10's base, ours and ours minus base; stage 10b adds ``mp``. With --trials K
only trials 0 to K-1 count, the same for both models. Per model: average reward with a 95 percent bootstrap interval
over tasks (trials averaged inside a task), pass^k for k up to the trials (tau2's estimator: the mean over tasks of
C(c, k) / C(n, k)), termination reasons, agent requests within 10 percent of the server's context (131,072 tokens), tool
calls and tokens per conversation. Ours minus base: the per-task difference of mean reward, bootstrap over tasks
(10,000 resamples, seed 0); this is the primary number. Failure classes come from the scoring's own fields by the rule
in ``failure_class``, fixed before any full run was read.
"""

import argparse
import collections
import json
import math
import os
import random

CONTEXT = 131072
NEAR = 0.9 * CONTEXT
WRITE_TOOLS = {
    "retail": {
        "cancel_pending_order", "exchange_delivered_order_items", "modify_pending_order_address",
        "modify_pending_order_items", "modify_pending_order_payment", "modify_user_address",
        "return_delivered_order_items",
    },
    "airline": {
        "book_reservation", "cancel_reservation", "send_certificate", "update_reservation_baggages",
        "update_reservation_flights", "update_reservation_passengers",
    },
}  # fmt: skip
# Nebius list prices of moonshotai/Kimi-K3.1-Pro, USD per token (live list read 2026-12-07 01:21 KST).
PRICE_IN, PRICE_OUT = 2.0e-6, 10.0e-6


def failure_class(sim: dict, domain: str) -> str:
    """A failed conversation's class, from the scoring's fields and the agent's calls.

    forbidden action: the agent called a write tool the task's expected actions do not call (or wrote at all on a task
    that expects no write). refused or gave up: no such write, and some expected write was never attempted (no call of
    that tool), whatever the ending (transfer, stop, refusal). other: everything else (an expected write tried with
    wrong arguments, a missed message or assertion, a database mismatch from a right-kind write)."""
    checks = sim["reward_info"].get("action_checks") or []
    expected = {c["action"]["name"] for c in checks if c.get("tool_type") == "write"}
    called = [
        call["name"] for m in sim["messages"] if m["role"] == "assistant" for call in (m.get("tool_calls") or [])
    ]
    writes = {name for name in called if name in WRITE_TOOLS[domain]}
    if writes - expected:
        return "forbidden action"
    if expected - set(called):
        return "refused or gave up"
    return "other"


def load(folder: str, domain: str, trials: int | None) -> list[dict]:
    with open(os.path.join(folder, f"en-{domain}", "results.json"), encoding="utf-8") as handle:
        sims = json.load(handle)["simulations"]
    return [s for s in sims if trials is None or s["trial"] < trials]


def bootstrap(values: list[float], resamples: int = 10000, seed: int = 0) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    return means[int(0.025 * resamples)], means[int(0.975 * resamples) - 1]


def per_task(sims: list[dict]) -> dict[str, list[float]]:
    out = collections.defaultdict(list)
    for s in sims:
        out[s["task_id"]].append(float(s["reward_info"]["reward"]))
    return out


def pass_hat(tasks: dict[str, list[float]], k: int) -> float:
    vals = []
    for rewards in tasks.values():
        n, c = len(rewards), sum(1 for r in rewards if r >= 1.0)
        vals.append(math.comb(c, k) / math.comb(n, k) if n >= k else float("nan"))
    return sum(vals) / len(vals)


def describe(sims: list[dict], domain: str) -> dict:
    tasks = per_task(sims)
    means = [sum(v) / len(v) for v in tasks.values()]
    low, high = bootstrap(means)
    trials = min(len(v) for v in tasks.values())
    usage = collections.Counter()
    near = requests = 0
    for s in sims:
        for m in s["messages"]:
            u = m.get("usage") or {}
            if m["role"] == "assistant":
                usage["tool calls"] += len(m.get("tool_calls") or [])
                if u:
                    requests += 1
                    usage["agent in"] += u["prompt_tokens"]
                    usage["agent out"] += u["completion_tokens"]
                    near += u["prompt_tokens"] + u["completion_tokens"] >= NEAR
            elif m["role"] == "user" and u:
                usage["user calls"] += 1
                usage["user in"] += u["prompt_tokens"]
                usage["user out"] += u["completion_tokens"]
    failed = [s for s in sims if s["reward_info"]["reward"] < 1.0]
    return {
        "conversations": len(sims),
        "tasks": len(tasks),
        "trials": trials,
        "average reward": sum(means) / len(means),
        "interval": (low, high),
        "pass^k": {k: pass_hat(tasks, k) for k in range(1, trials + 1)},
        "termination": collections.Counter(s["termination_reason"] for s in sims),
        "agent requests": requests,
        "requests within 10% of context": near,
        "per conversation": {k: v / len(sims) for k, v in usage.items()},
        "user cost": (usage["user in"] * PRICE_IN + usage["user out"] * PRICE_OUT),
        "failures": collections.Counter(failure_class(s, domain) for s in failed),
        "tasks map": tasks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--trials", type=int, default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--models", nargs="+", default=["base", "ours"])
    parser.add_argument("--pairs", nargs="*", default=["ours-base"])
    args = parser.parse_args()
    lines = []
    for domain in ("retail", "airline"):
        found = {}
        for model in args.models:
            for runs in args.runs:
                folder = os.path.join(runs, f"{model}-{domain}")
                if os.path.exists(os.path.join(folder, f"en-{domain}", "results.json")):
                    found[model] = describe(load(folder, domain, args.trials), domain)
                    break
        if not found:
            continue
        lines += [f"## {domain}", ""]
        lines += ["| | " + " | ".join(found) + " |", "|---|" + "---|" * len(found)]
        keys = ("conversations", "tasks", "trials")
        for key in keys:
            lines.append(f"| {key} | " + " | ".join(str(d[key]) for d in found.values()) + " |")
        lines.append(
            "| average reward [95% bootstrap over tasks] | "
            + " | ".join(
                f"{d['average reward']:.3f} [{d['interval'][0]:.3f}, {d['interval'][1]:.3f}]" for d in found.values()
            )
            + " |"
        )
        ks = sorted({k for d in found.values() for k in d["pass^k"]})
        for k in ks:
            lines.append(
                f"| pass^{k} | " + " | ".join(f"{d['pass^k'].get(k, float('nan')):.3f}" for d in found.values()) + " |"
            )
        reasons = sorted({r for d in found.values() for r in d["termination"]})
        for r in reasons:
            lines.append(
                f"| ended by {r} | " + " | ".join(str(d["termination"].get(r, 0)) for d in found.values()) + " |"
            )
        lines.append(
            "| agent requests within 10% of the context (of all) | "
            + " | ".join(f"{d['requests within 10% of context']} of {d['agent requests']}" for d in found.values())
            + " |"
        )
        for key in ("tool calls", "agent in", "agent out", "user calls", "user in", "user out"):
            lines.append(
                f"| {key} per conversation | "
                + " | ".join(f"{d['per conversation'].get(key, 0):.1f}" for d in found.values())
                + " |"
            )
        lines.append(
            "| simulator cost at list price, USD | "
            + " | ".join(f"{d['user cost']:.2f}" for d in found.values())
            + " |"
        )
        for cls in ("forbidden action", "refused or gave up", "other"):
            lines.append(
                f"| failed: {cls} | " + " | ".join(str(d["failures"].get(cls, 0)) for d in found.values()) + " |"
            )
        for pair in args.pairs:
            first, second = pair.split("-")
            if first not in found or second not in found:
                continue
            a, b = found[second]["tasks map"], found[first]["tasks map"]
            common = sorted(set(a) & set(b), key=int)
            diffs = [sum(b[t]) / len(b[t]) - sum(a[t]) / len(a[t]) for t in common]
            low, high = bootstrap(diffs)
            better = sum(d > 0 for d in diffs)
            worse = sum(d < 0 for d in diffs)
            name = {"mp": "MP"}.get(first, first)
            lines += [
                "",
                f"**{name[0].upper()}{name[1:]} minus {second}, {domain}, paired by task ({len(common)} tasks, trials "
                f"averaged inside a task): {sum(diffs) / len(diffs):+.3f} [{low:+.3f}, {high:+.3f}]**; {name} higher on "
                f"{better} tasks, lower on {worse}, equal on {len(common) - better - worse}.",
            ]
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text + "\n")
    print(text)  # noqa: T201


if __name__ == "__main__":
    main()
