"""Saved toolworlds episodes as rows for ``halo run score-offline-grpo``: per episode one row whose ``prompt`` is every
message before the first assistant message and whose one completion is the rest.

    python -m scripts.environments.whitecircle.write_offline_grpo_rows <episodes.jsonl> --limit 10 --output rows.jsonl
"""

import argparse
import json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episodes", help="episodes.jsonl of an eval run")
    parser.add_argument("--limit", type=int, required=True, help="rows written")
    parser.add_argument("--output", required=True, help="JSONL file for the rows")
    args = parser.parse_args()
    rows = []
    with open(args.episodes, encoding="utf-8") as handle:
        for episode in map(json.loads, handle):
            if episode.get("type") != "episode" or len(rows) == args.limit:
                continue
            messages = episode["messages"]
            first = next(i for i, m in enumerate(messages) if m["role"] == "assistant")
            rows.append({"id": episode["id"], "prompt": messages[:first], "completions": [messages[first:]]})
    with open(args.output, "w", encoding="utf-8") as out:
        out.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print(f"{len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
