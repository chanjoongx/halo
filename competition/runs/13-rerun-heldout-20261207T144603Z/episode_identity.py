"""Per seed: how many tasks two episode files played identically (tool-call ids left out), and the verdict changes."""

import json
import sys


def norm(messages):
    out = []
    for m in messages:
        calls = [(c["function"]["name"], c["function"]["arguments"]) for c in (m.get("tool_calls") or [])]
        out.append((m["role"], m.get("content"), calls))
    return json.dumps(out)


def episodes(path):
    with open(path, encoding="utf-8") as handle:
        rows = map(json.loads, handle)
        return {e["id"]: e for e in rows if e.get("type", "episode") == "episode"}


def verified(e):
    return bool(e["toolworlds"]["verdict"]["verified_success"])


for pair in sys.argv[1:]:
    first, second = pair.split(",")
    a, b = episodes(first), episodes(second)
    assert a.keys() == b.keys(), pair
    same = {k for k in a if norm(a[k]["messages"]) == norm(b[k]["messages"])}
    up = sum(1 for k in a if k not in same and not verified(a[k]) and verified(b[k]))
    down = sum(1 for k in a if k not in same and verified(a[k]) and not verified(b[k]))
    flips_same = sum(1 for k in same if verified(a[k]) != verified(b[k]))
    sys.stdout.write(
        f"{first} vs {second}: identical {len(same)} of {len(a)}, verified {sum(map(verified, a.values()))} and "
        f"{sum(map(verified, b.values()))}, changed in identical {flips_same}, in the others up {up} down {down}\n"
    )
