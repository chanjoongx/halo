"""Judge calls and cost per step of an audited run, read from its step rows (``step_table_toolworlds --json``).

A host that returns no cost (OpenAI's own API) leaves Halo's ``judge/audit/cost_usd`` empty and Halo logs no input
tokens, so the cost is priced from tokens: output tokens per call are the logged ``judge/audit/completion_tokens``;
input tokens per call are estimated as ``--base-input`` (measured on base-model episodes) plus ``--input-per-gen-token``
times the step's generated tokens per episode above ``--base-gen-tokens``. Prints per step and a projection to
``--steps`` from the mean of the last ``--last`` steps.

    python -X utf8 -m scripts.environments.training.judge_cost_toolworlds steps.json [--steps 40] [--last 5]
"""

import argparse
import json
import statistics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rows", help="step rows written by step_table_toolworlds --json")
    parser.add_argument("--episodes-per-step", type=int, default=128, help="episodes in one training step")
    parser.add_argument("--base-input", type=float, default=2703.0, help="input tokens per call on base episodes")
    parser.add_argument("--base-gen-tokens", type=float, default=335.0, help="generated tokens per base episode")
    parser.add_argument(
        "--input-per-gen-token",
        type=float,
        default=1.5,
        help="judge input tokens per generated token past the base episode's",
    )
    parser.add_argument("--usd-in", type=float, default=1.0, help="per million input tokens")
    parser.add_argument("--usd-out", type=float, default=5.0, help="per million output tokens")
    parser.add_argument("--steps", type=int, default=40, help="steps of the whole run, for the projection")
    parser.add_argument("--last", type=int, default=5, help="recent steps whose mean cost projects the rest")
    args = parser.parse_args()
    with open(args.rows, encoding="utf-8") as handle:
        rows = json.load(handle)
    costs = []
    print("| step | calls | output tok per call | input tok per call (est.) | cost USD (est.) |")
    print("|---|---|---|---|---|")
    for step, row in enumerate(rows, start=1):
        calls = round(row["outcome/audit_sent"] * args.episodes_per_step)
        out = float(row.get("judge/audit/completion_tokens") or 0.0)
        extra = max(0.0, float(row["episode/generation_tokens"]) - args.base_gen_tokens)
        inp = args.base_input + args.input_per_gen_token * extra
        cost = calls * (inp * args.usd_in + out * args.usd_out) / 1e6
        costs.append(cost)
        print(f"| {step} | {calls} | {out:.0f} | {inp:.0f} | {cost:.4f} |")
    so_far = sum(costs)
    recent = statistics.fmean(costs[-args.last :]) if costs else 0.0
    projected = so_far + recent * max(0, args.steps - len(costs))
    print(
        f"\nsteps {len(costs)}, cost so far ${so_far:.2f}, mean of the last {args.last} ${recent:.4f}, "
        f"projected to step {args.steps} ${projected:.2f}"
    )


if __name__ == "__main__":
    main()
