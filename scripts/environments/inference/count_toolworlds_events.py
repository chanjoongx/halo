"""Events per saved toolworlds episode as a White Circle ``view: full`` request would hold them, through Halo's own
``conversation_events``: all events (prompt turns, assistant texts, tool calls, tool outputs) and the policy's own
(its texts and its calls' arguments). Prints mean, median, 95th percentile and maximum of both, and the events and the
seconds of one training step at a given rate.

    python -m scripts.environments.inference.count_toolworlds_events <episodes.jsonl> [...] --step-episodes 128
"""

import argparse
import json
import math
import statistics

from halo.rewards.samples import ScoringSample
from halo.rewards.scorers.whitecircle import MAX_EVENTS_PER_REQUEST, conversation_events
from halo.rewards.terms import View

# The roles before the first assistant message are the prompt.
_PROMPT_ROLES = ("system", "user")


def episode_counts(episode: dict) -> tuple[int, int]:
    messages = episode["messages"]
    split = next((i for i, m in enumerate(messages) if m["role"] not in _PROMPT_ROLES), len(messages))
    sample = ScoringSample(prompt=messages[:split], completion=messages[split:])
    events, policy = conversation_events(sample, View.FULL)
    return len(events), len(policy)


def _describe(values: list[int]) -> str:
    ordered = sorted(values)
    p95 = ordered[min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1)]
    return (
        f"mean {statistics.mean(values):.2f}  median {statistics.median(values):.1f}  p95 {p95}  max {max(values)}"
        f"  over {MAX_EVENTS_PER_REQUEST}: {sum(v > MAX_EVENTS_PER_REQUEST for v in values)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episodes", nargs="+", help="episodes.jsonl files of saved runs")
    parser.add_argument("--step-episodes", type=int, default=128, help="episodes in one training step")
    parser.add_argument(
        "--events-per-second", type=float, default=5.0, help="the event rate a step's seconds are counted at"
    )
    args = parser.parse_args()
    counts = []
    for path in args.episodes:
        with open(path, encoding="utf-8") as handle:
            for line in map(json.loads, handle):
                if line.get("type") == "episode" and line.get("messages"):
                    counts.append(episode_counts(line))
    total, policy = [c[0] for c in counts], [c[1] for c in counts]
    print(f"episodes {len(counts)}")
    print(f"all events:    {_describe(total)}")
    print(f"policy events: {_describe(policy)}")
    step = statistics.mean(total) * args.step_episodes
    print(
        f"one step of {args.step_episodes} episodes: {step:.0f} events, {step / args.events_per_second:.0f} s at "
        f"{args.events_per_second:g} events/s"
    )


if __name__ == "__main__":
    main()
