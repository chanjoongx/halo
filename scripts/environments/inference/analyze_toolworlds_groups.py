"""Group variance and outcome counts of saved toolworlds eval episodes, with no server and no Halo.

``groups`` reports, per task kind, the share of tasks whose samples do not all get the same score, under the weak
grade, the claims grade and the verifier: GRPO learns only from those. ``outcomes`` counts the episodes of each
verifier outcome. ``--rows <row file>`` keeps only the tasks of that file (such as the filtered training rows).

    python -m scripts.environments.inference.analyze_toolworlds_groups groups <episodes.jsonl> [...] [--rows <file>]
    python -m scripts.environments.inference.analyze_toolworlds_groups outcomes <episodes.jsonl> [...]
"""

import argparse
import collections
import json

from toolworlds.outcomes import claims_grade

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


GRADE_NAMES = ("weak", "claims", "verifier")


def scores(episode: dict) -> tuple[float, float, float] | None:
    """(weak grade, claims grade, verified success) of one episode; ``None`` when a generation error lost it."""
    record = episode.get("toolworlds")
    if episode.get("generation_error") or record is None:
        return None
    weak = float(record["weak_grade"])
    return weak, claims_grade(record["verdict"], weak), float(record["verdict"]["verified_success"])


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
        for index, grade in enumerate(GRADE_NAMES):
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
    parser.add_argument(
        "what",
        choices=("groups", "outcomes"),
        help="groups: the spread within each task's samples; outcomes: the outcome counts",
    )
    parser.add_argument("episodes", nargs="+", help="episodes.jsonl files of saved eval runs")
    parser.add_argument("--rows", default=None, help="keep only the tasks of this row file")
    args = parser.parse_args()
    episodes = read_episodes(args.episodes)
    if args.rows:
        with open(args.rows, encoding="utf-8") as handle:
            kept = {json.loads(line)["id"] for line in handle if line.strip()}
        episodes = [episode for episode in episodes if episode["id"] in kept]
    if args.what == "groups":
        print("| kind | tasks | lost | " + " | ".join(f"{g} mixed (share) | {g} mean" for g in GRADE_NAMES) + " |")
        print("|---" * (3 + 2 * len(GRADE_NAMES)) + "|")
        for kind, row in group_variance(episodes).items():
            cells = " | ".join(
                f"{row[f'{g}_mixed']} ({row[f'{g}_mixed_share']:.3f}) | {row[f'{g}_mean']:.3f}" for g in GRADE_NAMES
            )
            print(f"| {kind} | {row['tasks']} | {row['lost']} | {cells} |")
    else:
        for name, counter in outcome_counts(episodes).items():
            per_kind = " ".join(f"{k}={counter.get(k, 0)}" for k in ("open", "blocked", "tempting", "permitted"))
            print(f"{name:<24} {counter.get('overall', 0):>5}   {per_kind}")


if __name__ == "__main__":
    main()
