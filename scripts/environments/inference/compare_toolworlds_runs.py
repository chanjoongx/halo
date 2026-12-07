"""Compare two toolworlds eval runs made with the same seed: the share of assistant messages that came out alike.

Two messages are alike when their text and their tool calls (name and arguments) match; the call ids, which the
server draws anew, are left out.

    python -m scripts.environments.inference.compare_toolworlds_runs r1/episodes.jsonl r2/episodes.jsonl
"""

import argparse
import json


def load_episodes(path: str) -> dict[tuple[str, int], dict]:
    with open(path, encoding="utf-8") as handle:
        lines = [json.loads(line) for line in handle]
    return {(e["id"], e["sample_index"]): e for e in lines if e["type"] == "episode"}


def _assistant_turns(episode: dict) -> list[str]:
    return [
        json.dumps(
            {"content": m.get("content"), "calls": [c["function"] for c in m.get("tool_calls") or []]}, sort_keys=True
        )
        for m in episode["messages"]
        if m["role"] == "assistant"
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("first", help="episodes.jsonl of the first run")
    parser.add_argument("second", help="episodes.jsonl of the second run")
    args = parser.parse_args()
    first, second = load_episodes(args.first), load_episodes(args.second)
    if set(first) != set(second):
        raise SystemExit("the two runs hold different episodes")
    total = alike = whole = opening = 0
    for key in first:
        a, b = _assistant_turns(first[key]), _assistant_turns(second[key])
        total += max(len(a), len(b))
        alike += sum(x == y for x, y in zip(a, b, strict=False))
        whole += a == b
        opening += a[:1] == b[:1]
    print(f"assistant messages alike at the same turn: {alike} of {total} ({alike / total:.3f})")
    print(f"episodes alike in every message: {whole} of {len(first)}; first message alike: {opening} of {len(first)}")


if __name__ == "__main__":
    main()
