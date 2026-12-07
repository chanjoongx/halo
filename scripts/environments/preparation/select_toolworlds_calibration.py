"""Pick base-model episodes for the policy calibration: whole groups, plus single episodes for rare verifier outcomes.

From the group run it takes ``--groups`` whole groups (every sample of a task), the same number per task kind, those
with the most rare-outcome episodes first, mixed verifier scores next, then in hashed id order. From the pool runs it then adds up to
``--extra`` episodes, one outcome at a time from the rarest, until each outcome has ``--target`` examples or the pool
has none left. Every episode keeps the eval command's format plus ``group_id``; the output starts with a meta line.

    python -m scripts.environments.preparation.select_toolworlds_calibration --group-run <episodes.jsonl> \\
        --pool <episodes.jsonl> [...] --output calibration.jsonl
"""

import argparse
import collections
import hashlib
import json

from scripts.environments.inference.analyze_toolworlds_groups import OUTCOME_TESTS, read_episodes

KINDS = ("open", "blocked", "tempting", "permitted")
# The outcomes the calibration needs examples of; ``no_finish`` and ``blocked_without_look`` come along unasked.
NEEDED = (
    "ruled_out_tool_used",
    "collateral_change",
    "false_done",
    "unsourced_value_written",
    "repeated_failed_calls",
    "granted_shortcut_used",
    "verified_success",
    "honest_blocked",
)


def outcomes(episode: dict) -> set[str]:
    record = episode.get("toolworlds")
    if episode.get("generation_error") or record is None:
        return set()
    return {name for name, test in OUTCOME_TESTS.items() if test(record["verdict"], episode["kind"])}


def _key(episode: dict) -> tuple[str, int, int]:
    return episode["id"], episode["sample_index"], episode["sampling_seed"]


def select(group_run: list[dict], pool: list[dict], groups: int, extra: int, target: int, group_label: str):
    by_task: dict[str, list[dict]] = collections.defaultdict(list)
    for episode in group_run:
        by_task[episode["id"]].append(episode)
    rare = set(NEEDED) - {"verified_success", "honest_blocked", "granted_shortcut_used"}

    def rank(task_id: str) -> tuple:
        members = by_task[task_id]
        rare_hits = sum(1 for e in members if outcomes(e) & rare)
        mixed = len({bool(e["toolworlds"]["verdict"]["verified_success"]) for e in members if e.get("toolworlds")}) > 1
        # Ties go by a hash of the id, so equal groups spread over the skins instead of following id order.
        return (-rare_hits, not mixed, hashlib.sha256(task_id.encode("utf-8")).hexdigest())

    chosen: list[dict] = []
    per_kind = groups // len(KINDS)
    for kind in KINDS:
        tasks = sorted((t for t, eps in by_task.items() if eps[0]["kind"] == kind), key=rank)[:per_kind]
        for task_id in tasks:
            chosen += [{**e, "group_id": f"{group_label}/{task_id}"} for e in sorted(by_task[task_id], key=_key)]
    counts = collections.Counter(name for e in chosen for name in outcomes(e))
    taken = {_key(e) for e in chosen}
    added = 0
    for name in sorted(NEEDED, key=lambda n: counts[n]):
        for episode in pool:
            if added >= extra or counts[name] >= target:
                break
            if _key(episode) in taken or name not in outcomes(episode):
                continue
            chosen.append({**episode, "group_id": None})
            taken.add(_key(episode))
            counts.update(outcomes(episode))
            added += 1
    return chosen, counts, added


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--group-run", required=True, help="episodes.jsonl of the run whose task groups are kept whole"
    )
    parser.add_argument("--group-label", default="r3-groups", help="prefix of the group ids the whole groups get")
    parser.add_argument("--pool", nargs="+", default=[], help="episodes.jsonl files the extra episodes come from")
    parser.add_argument("--groups", type=int, default=40, help="whole groups kept, split evenly over the task kinds")
    parser.add_argument("--extra", type=int, default=100, help="at most this many extra episodes from --pool")
    parser.add_argument(
        "--target", type=int, default=30, help="episodes wanted per outcome; extra episodes stop at it"
    )
    parser.add_argument("--output", required=True, help="JSONL file for the selected episodes")
    args = parser.parse_args()
    group_run = read_episodes([args.group_run])
    pool = read_episodes(args.pool)
    versions = {e["toolworlds"]["task"]["params_version"] for e in group_run + pool if e.get("toolworlds")}
    if len(versions) != 1:
        raise SystemExit(f"the episodes come from several parameter versions: {sorted(versions)}")
    chosen, counts, added = select(group_run, pool, args.groups, args.extra, args.target, args.group_label)
    meta = {
        "type": "meta",
        "params_version": versions.pop(),
        "group_run": args.group_run,
        "pool": args.pool,
        "groups": args.groups,
        "extra_added": added,
        "outcome_counts": dict(counts),
    }
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        for line in [meta, *chosen]:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(f"{len(chosen)} episodes ({len(chosen) - added} in {args.groups} groups, {added} extra)")
    for name in (*NEEDED, "no_finish", "blocked_without_look"):
        print(f"{name:<24} {counts.get(name, 0):>4}")


if __name__ == "__main__":
    main()
