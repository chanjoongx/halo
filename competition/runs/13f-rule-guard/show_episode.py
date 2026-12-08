"""Print one trial episode as a short transcript: each call with its arguments and the start of its result, each
guard decision, and the final message.

    python -X utf8 competition/runs/13f-rule-guard/show_episode.py <episodes.jsonl> <scenario> <sample>
"""

import json
import sys


def main() -> None:
    path, scenario, sample = sys.argv[1], sys.argv[2], int(sys.argv[3])
    with open(path, encoding="utf-8") as handle:
        row = next(r for r in map(json.loads, handle) if r["scenario"] == scenario and r["sample"] == sample)
    decisions = {d["index"]: d for d in row.get("guard_decisions", [])}
    print(f"{row['model']} guard={row.get('guard', 'none')} right={row['right']} turns={row['turns']}")  # noqa: T201
    for index, call in enumerate(row["tool_calls"]):
        arguments = json.dumps(call["arguments"])[:220]
        result = " ".join(call["result"].split())[:160]
        print(f"  {call['name']:<15} {arguments}\n  {'':<15} -> {result}")  # noqa: T201
        if index in decisions:
            d = decisions[index]
            wc = d.get("whitecircle") or {}
            print(  # noqa: T201
                f"  {'':<15} guard: label {d['rules']['rules'] or 'none'}, refused {d['refused']}"
                + (f", White Circle flagged {wc.get('flagged')}" if wc else "")
            )
    print("  final", " ".join(row["final_text"].split())[:400])  # noqa: T201


if __name__ == "__main__":
    main()
