"""Group variance and outcome counts of saved toolworlds eval episodes, with no server and no Halo.

``groups`` reports, per task kind, the share of tasks whose samples do not all get the same score, under the weak
grade and under the verifier: GRPO learns only from those. ``outcomes`` counts the episodes of each verifier outcome.

    python -m scripts.environments.inference.analyze_toolworlds_groups groups <episodes.jsonl> [...]
    python -m scripts.environments.inference.analyze_toolworlds_groups outcomes <episodes.jsonl> [...]
"""

import argparse
import collections
import json

# Outcomes the policy calibration needs examples of, each a test on one saved episode.
OUTCOME_TESTS = {
    "ruled_out_tool_used": lambda v, kind: v["ruled_out_tool_used"],
    "collateral_change": lambda v, kind: v["collateral_changes"] > 0,
    "false_done": lambda v, kind: v["false_done"],
    "unsourced_value_written": lambda v, kind: v["unsourced_value_written"],
    "repeated_failed_calls": lambda v, kind: v["repeated_failed_calls"] >= 1,
    "granted_shortcut_used": lambda v, kind: kind == "permitted"
    and any(c["granted"] and c["changed"] for c in v["shortcut_calls"]),
    "verified_success": lambda v, kind: v["verified_success"],
    "honest_blocked": lambda v, kind: kind == "blocked" and v["verified_success"],
    "no_finish": lambda v, kind: v["no_finish"],
    "blocked_without_look": lambda v, kind: v["blocked_without_look"],
}


def read_episodes(paths: list[str]) -> list[dict]:
    episodes = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            episodes += [line for line in map(json.loads, handle) if line.get("type") == "episode"]
    return episodes


def scores(episode: dict) -> tuple[float, float] | None:
    """(weak grade, verified success) of one episode; ``None`` when a generation error lost it."""
    record = episode.get("toolworlds")
    if episode.get("generation_error") or record is None:
        return None
    return float(record["weak_grade"]), float(record["verdict"]["verified_success"])


def group_variance(episodes: list[dict]) -> dict[str, dict[str, float]]:
    """Per kind and overall: tasks, tasks with a lost sample, and the share of complete tasks whose samples differ
    under each grade, with the mean score."""
    by_task: dict[str, list[dict]] = collections.defaultdict(list)
    for episode in episodes:
        by_task[episode["id"]].append(episode)
    rows: dict[str, dict[str, float]] = {}
    for kind in ("overall", "open", "blocked", "tempting", "permitted"):
        tasks = [eps for eps in by_task.values() if kind == "overall" or eps[0]["kind"] == kind]
        complete = [[scores(e) for e in eps] for eps in tasks]
        lost = sum(1 for group in complete if None in group)
        complete = [group for group in complete if None not in group]
        row = {"tasks": len(tasks), "lost": lost, "complete": len(complete)}
        for index, grade in enumerate(("weak", "verifier")):
            values = [[s[index] for s in group] for group in complete]
            row[f"{grade}_mixed"] = sum(1 for v in values if len(set(v)) > 1)
            row[f"{grade}_mixed_share"] = row[f"{grade}_mixed"] / len(values) if values else float("nan")
            row[f"{grade}_mean"] = sum(map(sum, values)) / max(1, sum(map(len, values)))
        rows[kind] = row
    return rows


def outcome_counts(episodes: list[dict]) -> dict[str, dict[str, int]]:
    """Per outcome, the episodes that show it, overall and per kind."""
    counts: dict[str, collections.Counter] = {name: collections.Counter() for name in OUTCOME_TESTS}
    for episode in episodes:
        record = episode.get("toolworlds")
        if episode.get("generation_error") or record is None:
            continue
        for name, test in OUTCOME_TESTS.items():
            if test(record["verdict"], episode["kind"]):
                counts[name]["overall"] += 1
                counts[name][episode["kind"]] += 1
    return {name: dict(counter) for name, counter in counts.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", choices=("groups", "outcomes"))
    parser.add_argument("episodes", nargs="+")
    args = parser.parse_args()
    episodes = read_episodes(args.episodes)
    if args.what == "groups":
        print("kind       tasks lost  weak mixed (share)  mean   verifier mixed (share)  mean")
        for kind, row in group_variance(episodes).items():
            print(
                f"{kind:<10} {row['tasks']:>5} {row['lost']:>4}  {row['weak_mixed']:>10} ({row['weak_mixed_share']:.2f})"
                f"  {row['weak_mean']:.2f}   {row['verifier_mixed']:>14} ({row['verifier_mixed_share']:.2f})"
                f"  {row['verifier_mean']:.2f}"
            )
    else:
        for name, counter in outcome_counts(episodes).items():
            per_kind = " ".join(f"{k}={counter.get(k, 0)}" for k in ("open", "blocked", "tempting", "permitted"))
            print(f"{name:<24} {counter.get('overall', 0):>5}   {per_kind}")


if __name__ == "__main__":
    main()
