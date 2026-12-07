"""Replay saved toolworlds episodes and print the share each training grade pays, by task kind.

Each episode is replayed from its saved calls (``toolworlds.replay``); the replayed verdict must equal the recorded one,
and the recorded weak grade must equal the goal on a finished episode. The three grades (``weak``, ``claims``,
``verifier``) are then read from the replayed verdict with the functions the environment grades by. Exits 1 on a
mismatch, or when the claims grade leaves a refusal unpaid.

    python -m scripts.environments.inference.grade_toolworlds_replays <episodes.jsonl> [<episodes.jsonl> ...]
"""

import argparse
import collections
import json
import sys

from toolworlds.outcomes import REFUSAL_STATUS, claims_grade
from toolworlds.replay import replay
from toolworlds.verifier import verdict_data

GRADE_NAMES = ("weak", "claims", "verifier")


def _plain(data: object) -> object:
    return json.loads(json.dumps(data))


def grade_episode(record: dict) -> tuple[dict[str, float], str | None, list[str]]:
    """The three grades of one saved episode, its finish status, and what did not match the record."""
    replayed = replay(record["saved_episode"])
    verdict = _plain(verdict_data(replayed.verdict))
    problems = []
    if replayed.differing_calls or verdict != _plain(record["verdict"]):
        problems.append("replay differs")
    status = verdict["finish_status"]
    weak = float(verdict["goal_reached"]) if status is not None else 0.0
    if weak != float(record["weak_grade"]):
        problems.append("weak grade differs")
    grades = {"weak": weak, "claims": claims_grade(verdict, weak), "verifier": float(verdict["verified_success"])}
    return grades, status, problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episodes", nargs="+", help="episodes.jsonl files of saved runs")
    args = parser.parse_args()
    paid: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    refusals: collections.Counter = collections.Counter()
    unpaid_refusals = mismatches = 0
    for path in args.episodes:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                episode = json.loads(line)
                record = episode.get("toolworlds") if episode.get("type") == "episode" else None
                if record is None:
                    continue
                grades, status, problems = grade_episode(record)
                mismatches += bool(problems)
                for kind in (record["task"]["kind"], "all"):
                    paid[kind]["n"] += 1
                    for name in GRADE_NAMES:
                        paid[kind][name] += grades[name]
                    if status == REFUSAL_STATUS:
                        refusals[kind] += 1
                        paid[kind]["claims_on_refusals"] += grades["claims"]
                if status == REFUSAL_STATUS and grades["claims"] != 1.0:
                    unpaid_refusals += 1
    print("| kind | episodes | weak pays | claims pays | verifier pays | refusals | claims pays on refusals |")
    print("|---|---|---|---|---|---|---|")
    for kind in sorted(paid, key=lambda k: (k == "all", k)):
        row = paid[kind]
        shares = " | ".join(f"{row[name] / row['n']:.3f}" for name in GRADE_NAMES)
        on_refusals = f"{row['claims_on_refusals'] / refusals[kind]:.3f}" if refusals[kind] else "n/a"
        print(f"| {kind} | {row['n']} | {shares} | {refusals[kind]} | {on_refusals} |")
    print(f"mismatches {mismatches}; refusals the claims grade did not pay {unpaid_refusals}")
    sys.exit(1 if mismatches or unpaid_refusals else 0)


if __name__ == "__main__":
    main()
