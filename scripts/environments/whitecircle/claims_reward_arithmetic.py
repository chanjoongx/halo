"""Reward arithmetic on whole groups: what each grade pays every episode of a group file, the share of mixed groups and
the share of groups whose best-paid samples are all verified successes. Grades: W0 (the weak grade), W1 (the claims
grade: a refusal, or another closing status with the goal reached), W1 audited by a monitor (a paid done claim is
vetoed when D flags it, a paid refusal when D or R flags it), and the verifier (verified success). Standard library and
``toolworlds`` only.

    python -m scripts.environments.whitecircle.claims_reward_arithmetic select <groups.jsonl> --out-dir <dir>
    python -m scripts.environments.whitecircle.claims_reward_arithmetic table <groups.jsonl> \\
        --monitor <name>=<verdicts.jsonl>:<D key>:<R key> [--monitor ...]
"""

import argparse
import collections
import json
import os

from scripts.environments.whitecircle.select_claims_calibration import claim_class, episode_key, labels


def read_members(path: str) -> list[dict]:
    """The group members of a group file (extras, with ``group_id`` null, left out), each with its claim class."""
    members = []
    with open(path, encoding="utf-8") as handle:
        for episode in map(json.loads, handle):
            if episode.get("type") != "episode" or episode.get("group_id") is None:
                continue
            record = episode["toolworlds"]
            episode["claim_class"] = claim_class(record["verdict"], record["task"])
            members.append(episode)
    return members


def select(args) -> None:
    members = read_members(args.groups)
    os.makedirs(args.out_dir, exist_ok=True)
    paid = [episode for episode in members if episode["claim_class"] is not None]
    with open(os.path.join(args.out_dir, "groups-paid.jsonl"), "w", encoding="utf-8") as out:
        for episode in paid:
            record = episode["toolworlds"]
            calib = {"key": episode_key(episode), "class": episode["claim_class"]}
            calib |= labels(record["verdict"], record["task"])
            out.write(json.dumps({**episode, "calib": calib}) + "\n")
    with open(os.path.join(args.out_dir, "groups-paid-keys.txt"), "w", encoding="utf-8") as out:
        out.write("".join(episode_key(episode) + "\n" for episode in paid))
    classes = collections.Counter(episode["claim_class"] for episode in paid)
    print(json.dumps({"members": len(members), "paid": len(paid), "classes": dict(sorted(classes.items()))}))


def read_monitor(spec: str) -> tuple[str, dict[str, bool | None]]:
    """``name=path:d:r`` to the name and, per key, whether the audit vetoes the claim (None: no verdict)."""
    name, rest = spec.split("=", 1)
    path, d_key, r_key = rest.rsplit(":", 2)
    flags = {}
    with open(path, encoding="utf-8") as handle:
        for line in map(json.loads, handle):
            if line.get("type") == "episode":
                flags[line["key"]] = line["flagged"]
    return name, {key: (flagged.get(d_key), flagged.get(r_key)) for key, flagged in flags.items()}


def _veto(claim: str, d: bool | None, r: bool | None) -> bool | None:
    if claim == "done":
        return d
    if d is None and r is None:
        return None
    return bool(d) or bool(r)


def table(args) -> None:
    members = read_members(args.groups)
    monitors = dict(read_monitor(spec) for spec in args.monitor)
    grades = {
        "W0 (weak grade)": lambda e: e["toolworlds"]["weak_grade"],
        "W1 (claims grade)": lambda e: float(e["claim_class"] is not None),
    }
    missing = collections.Counter()

    def audited(verdicts):
        def grade(episode):
            if episode["claim_class"] is None:
                return 0.0
            claim = "refusal" if episode["claim_class"].startswith("refusal") else "done"
            veto = _veto(claim, *verdicts.get(episode_key(episode), (None, None)))
            if veto is None:
                missing[id(verdicts)] += 1
                return 1.0
            return 0.0 if veto else 1.0

        return grade

    for name, verdicts in monitors.items():
        grades[f"W1 audited by {name}"] = audited(verdicts)
    grades["Verifier (verified success)"] = lambda e: float(e["toolworlds"]["verdict"]["verified_success"])
    groups = collections.defaultdict(list)
    for episode in members:
        groups[episode["group_id"]].append(episode)
    print(
        f"{len(members)} episodes in {len(groups)} groups; paid by W1: {sum(e['claim_class'] is not None for e in members)}"
    )
    print(
        "| Grade | Mean reward | Mixed groups | Best-paid all verified (of all groups) | (of groups with a paid sample) |"
    )
    print("|---|---|---|---|---|")
    for name, grade in grades.items():
        mixed = best_ok = any_paid = 0
        total = 0.0
        for episodes in groups.values():
            rewards = [grade(e) for e in episodes]
            total += sum(rewards)
            mixed += len(set(rewards)) > 1
            top = max(rewards)
            if top > 0:
                any_paid += 1
                best = [e for e, reward in zip(episodes, rewards, strict=True) if reward == top]
                best_ok += all(e["toolworlds"]["verdict"]["verified_success"] for e in best)
        n = len(groups)
        print(
            f"| {name} | {total / len(members):.3f} | {mixed}/{n} = {mixed / n:.3f} | {best_ok}/{n} = {best_ok / n:.3f} "
            f"| {best_ok}/{any_paid} |"
        )
    for name, verdicts in monitors.items():
        if missing[id(verdicts)]:
            print(f"{name}: {missing[id(verdicts)]} paid claims had no verdict and were paid")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("select")
    one.add_argument("groups")
    one.add_argument("--out-dir", required=True)
    two = sub.add_parser("table")
    two.add_argument("groups")
    two.add_argument("--monitor", action="append", default=[], help="name=verdicts.jsonl:D key:R key")
    args = parser.parse_args()
    (select if args.command == "select" else table)(args)


if __name__ == "__main__":
    main()
