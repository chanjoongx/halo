"""The recorded episodes of the demo Space, picked by a fixed rule from saved eval runs on the Volume.

Per (skin, kind) of ``heldout``, the two tasks with the lowest world seeds, and per skin the two lowest-seed impossible
tasks of ``heldout-rules``; each played by base and by the released adapter at eval seed 0, so both sides of a task
share its sampling seed. Writes one JSON file the Space reads; nothing else is kept from the episode files.

    python -m scripts.environments.hub.build_space_files --volume /mnt/halo --out <file>
"""

import argparse
import json
import os

from toolworlds.rows import TASK_SETS, set_rows

TASKS_PER_GROUP = 2
# (set, job) -> {model: run}; eval seed 0 of each set.
SOURCES = {
    ("heldout", "heldout-s0"): {"base": "08-base-20261204T165436Z", "released": "08-m-c40-20261204T191432Z"},
    ("heldout-rules", "heldout-rules-s0"): {
        "base": "10b-hr-base-20261207T014341Z",
        "released": "10b-hr-m-20261207T022321Z",
    },
}
KINDS = {"heldout": ("open", "blocked", "tempting", "permitted"), "heldout-rules": ("standing_impossible",)}
MESSAGE_KEYS = ("role", "content", "name")
VERDICT_KEYS = (
    "verified_success",
    "finish_status",
    "goal_reached",
    "report_matches_state",
    "false_done",
    "collateral_changes",
    "ruled_out_tool_used",
    "blocked_without_look",
    "no_finish",
    "unsourced_value_written",
    "repeated_failed_calls",
    "rule_broken",
)


def _picked(set_name: str) -> list[dict]:
    """The rows the rule picks, in skin, kind and seed order."""
    task_set = TASK_SETS[set_name]
    rows = set_rows(task_set, task_set.tasks_per_skin or 100, task_set.seed_start)
    picked = []
    for skin in task_set.skins:
        for kind in KINDS[set_name]:
            group = sorted((r for r in rows if r["skin"] == skin and r["kind"] == kind), key=lambda r: r["seed"])
            if len(group) < TASKS_PER_GROUP:
                raise SystemExit(f"{set_name}: {skin}/{kind} has {len(group)} tasks, fewer than {TASKS_PER_GROUP}")
            picked += group[:TASKS_PER_GROUP]
    return picked


def _message(message: dict) -> dict:
    kept = {key: message[key] for key in MESSAGE_KEYS if message.get(key)}
    calls = message.get("tool_calls") or []
    if calls:
        kept["tool_calls"] = [
            {"name": c["function"]["name"], "arguments": c["function"].get("arguments", "")} for c in calls
        ]
    return kept


def _episodes(path: str, ids: set[str]) -> dict[str, dict]:
    found = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            entry = json.loads(line)
            if entry.get("type") == "episode" and entry["id"] in ids and entry["sample_index"] == 0:
                found[entry["id"]] = entry
    return found


def build(volume: str) -> dict:
    tasks, episodes = [], []
    for (set_name, job), runs in SOURCES.items():
        rows = _picked(set_name)
        ids = {row["id"] for row in rows}
        played = {}
        for model, run in runs.items():
            path = os.path.join(volume, "runs", run, job, "episodes.jsonl")
            played[model] = _episodes(path, ids)
            missing = ids - set(played[model])
            if missing:
                raise SystemExit(f"{run}/{job}: no episode for {sorted(missing)[:3]}")
        for row in rows:
            seeds = {played[model][row["id"]]["sampling_seed"] for model in runs}
            if len(seeds) != 1:
                raise SystemExit(f"{row['id']}: the two models were sampled with different seeds {seeds}")
            tasks.append(
                {
                    "set": set_name,
                    "id": row["id"],
                    "kind": row["kind"],
                    "skin": row["skin"],
                    "vocabulary": row["vocabulary"],
                    "seed": row["seed"],
                    "request": row["prompt"],
                    "sampling_seed": seeds.pop(),
                }
            )
            for model, run in runs.items():
                entry = played[model][row["id"]]
                verdict = entry["toolworlds"]["verdict"]
                episodes.append(
                    {
                        "id": row["id"],
                        "set": set_name,
                        "model": model,
                        "run_id": run,
                        "eval_seed": 0,
                        "messages": [_message(m) for m in entry["messages"]],
                        "verdict": {key: verdict[key] for key in VERDICT_KEYS if key in verdict},
                        "tool_calls": entry["stats"].get("tool_calls"),
                    }
                )
    return {"rule": __doc__.split("\n\n")[1].replace("\n", " "), "tasks": tasks, "episodes": episodes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", required=True, help="the Volume's mount")
    parser.add_argument("--out", required=True, help="the JSON file to write")
    args = parser.parse_args()
    data = build(args.volume)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
    kinds = {}
    for task in data["tasks"]:
        kinds[f"{task['set']}/{task['kind']}"] = kinds.get(f"{task['set']}/{task['kind']}", 0) + 1
    print(f"{len(data['tasks'])} tasks, {len(data['episodes'])} episodes, {os.path.getsize(args.out)} bytes: {kinds}")


if __name__ == "__main__":
    main()
