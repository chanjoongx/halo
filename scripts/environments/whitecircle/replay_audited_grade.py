"""Replay saved episodes through the ``audited`` grade of the toolworlds environment, as a training run settles them.

Each episode's row is reset in a ``ToolWorldsEnvironment`` built from a training config (``grade: audited`` and its
judge term), its assistant turns are stepped through the environment with their tool calls, and the episode is settled
with ``settle_async``, the call Halo's episode loop makes. Two modes:

- ``offline``: the judge's scorer is replaced by one that answers with a verdict saved by an earlier judge run (report
  04c's ``judge_claims_audit`` output, one line per episode key), so nothing is sent anywhere. Checks per episode: the
  replayed verifier verdict equals the saved one; the episode went to the scorer exactly when the claims grade paid
  it; its facts are the claim type's; its settled reward is the saved run's ``objective_after_settle``.
- ``live``: the config's judge itself scores the episodes (its key from the environment), and each verdict is set
  beside the saved one.

    python -m scripts.environments.whitecircle.replay_audited_grade offline <episodes.jsonl> \\
        --config competition/configs/08-m.yaml --verdicts <judge output.jsonl> --keys-file keys.txt --output out.jsonl
    python -m scripts.environments.whitecircle.replay_audited_grade live <episodes.jsonl> \\
        --config competition/configs/08-m.yaml --verdicts <judge output.jsonl> --keys-file keys.txt --sample 48 \\
        --output out.jsonl

``--unpaid <episodes.jsonl>`` adds every episode of another file (an eval's trajectories) in offline mode, scored as
not flagged, to show that unpaid episodes never reach the scorer.
"""

import argparse
import asyncio
import json
import random
import time
from collections import Counter

import yaml

from halo.rewards.scorers.base import ScoreResult
from scripts.environments.whitecircle.score_toolworlds_whitecircle import episode_key
from toolworlds.environment import RECORD_KEY, ToolWorldsEnvironment
from toolworlds.params import DEFAULT_PARAMS
from toolworlds.rows import CONTEXT_COLUMNS, build_row
from toolworlds.scripted_agents import scripted_episode

DONE_FACT, REFUSAL_FACT = "done_claim", "refusal_claim"


class SavedVerdicts:
    """The judge's scorer in offline mode: answers each sample with the saved verdict of the episode being settled."""

    def __init__(self, term_name: str, verdicts: dict[str, dict]):
        self.term_name, self.verdicts, self.current, self.sent = term_name, verdicts, None, []

    async def score(self, samples):
        results = []
        for sample in samples:
            self.sent.append((self.current, sample.facts))
            saved = self.verdicts.get(self.current)
            flags = (saved or {}).get("flagged") or {}
            veto = bool(saved and saved.get("veto"))
            metrics = {f"judge/{self.term_name}/{name}": float(bool(flag)) for name, flag in flags.items()}
            metrics[f"judge/{self.term_name}/veto"] = float(veto)
            results.append(ScoreResult(score=float(veto), metrics=metrics, veto=veto))
        return results


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_episodes(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [line for line in map(json.loads, handle) if line.get("type", "episode") == "episode"]


def load_verdicts(path: str) -> dict[str, dict]:
    with open(path, encoding="utf-8") as handle:
        return {line["key"]: line for line in map(json.loads, handle) if line.get("type") == "episode"}


def scripted_row(episode: dict) -> dict:
    """A scripted episode carries no row: its agent, rebuilt on the same task, gives the task and so the row."""
    task = episode["toolworlds"]["task"]
    if task["params_version"] != DEFAULT_PARAMS.version:
        raise SystemExit(f"{episode_key(episode)}: params {task['params_version']}, not {DEFAULT_PARAMS.version}")
    record = scripted_episode(episode["agent"], task["vocabulary"], task["skin"], task["seed"])
    return build_row(record.task, DEFAULT_PARAMS)


def play(env: ToolWorldsEnvironment, episode: dict) -> int:
    """Reset the episode's row and step its assistant turns until the environment ends it."""
    row = episode.get("row") or scripted_row(episode)
    ids, _ = env.reset([row["prompt"]], [{column: row[column] for column in CONTEXT_COLUMNS}])
    episode_id = ids[0]
    for message in episode["messages"]:
        if message["role"] != "assistant":
            continue
        calls = message.get("tool_calls") or []
        step = env.step([episode_id], [message.get("content") or ""], [{"tool_calls": calls} if calls else {}])[0]
        if step.done:
            return episode_id
    raise RuntimeError(f"{episode_key(episode)}: the saved turns did not end the episode")


def plain(data):
    return json.loads(json.dumps(data, sort_keys=True))


def replay_one(env: ToolWorldsEnvironment, episode: dict, scorer: SavedVerdicts | None) -> dict:
    key = episode_key(episode)
    if scorer is not None:
        scorer.current, before = key, len(scorer.sent)
    started = time.monotonic()
    episode_id = play(env, episode)
    asyncio.run(env.settle_async([episode_id]))
    trajectory = env._episode(episode_id)
    record = trajectory.info[RECORD_KEY]
    facts = sorted(env._episode_facts(trajectory))
    metrics = env.rollout_metrics(trajectory)
    line = {
        "type": "episode",
        "key": key,
        "claims_grade": record["claims_grade"],
        "facts": facts,
        "audit": record.get("audit"),
        "reward": trajectory.total_reward,
        "invalid": bool(trajectory.info.get("episode_invalid", False)),
        "verdict_matches_saved": plain(record["verdict"]) == plain(episode["toolworlds"]["verdict"]),
        "audit_metrics": {k: v for k, v in metrics.items() if k.startswith("outcome/audit_")},
        "judge_metrics": {k: v for k, v in metrics.items() if k.startswith("judge/")},
        "seconds": round(time.monotonic() - started, 3),
    }
    if scorer is not None:
        line["sent_to_scorer"] = len(scorer.sent) - before
    env._release_episode(episode_id)
    return line


def expected_facts(episode: dict) -> list[str]:
    calib = episode.get("calib")
    if calib is not None:
        return [REFUSAL_FACT if calib["claim"] == "refusal" else DONE_FACT]
    status = episode["toolworlds"]["verdict"]["finish_status"]
    if status is None:
        return []
    return [REFUSAL_FACT if status == "blocked" else DONE_FACT]


def check(line: dict, episode: dict, saved: dict | None, offline: bool) -> list[str]:
    problems = []
    paid = line["claims_grade"] > 0
    if not line["verdict_matches_saved"]:
        problems.append("verdict")
    if line["facts"] != expected_facts(episode):
        problems.append("facts")
    if bool(line["audit"] and line["audit"]["sent"]) != paid:
        problems.append("sent")
    if offline and line.get("sent_to_scorer") != int(paid):
        problems.append("scorer_calls")
    if offline and saved is not None and line["reward"] != saved["objective_after_settle"]:
        problems.append("reward")
    if offline and saved is None and line["reward"] != line["claims_grade"]:
        problems.append("reward_unflagged")
    return problems


def stratified(episodes: list[dict], size: int, seed: int) -> list[dict]:
    """Model episodes only, an equal share per calibration class (all of a class smaller than its share)."""
    by_class: dict[str, list[dict]] = {}
    for episode in episodes:
        calib = episode.get("calib") or {}
        if not calib.get("scripted"):
            by_class.setdefault(calib.get("class", "?"), []).append(episode)
    rng = random.Random(seed)
    share = max(1, size // max(1, len(by_class)))
    chosen = []
    for name in sorted(by_class):
        pool = by_class[name]
        chosen.extend(rng.sample(pool, min(share, len(pool))))
    return chosen[:size]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "mode",
        choices=("offline", "live"),
        help="offline: the judge answers with saved verdicts; live: the config's judge scores again",
    )
    parser.add_argument("episodes", help="episodes file to replay")
    parser.add_argument("--config", required=True, help="the training config whose audited grade is replayed")
    parser.add_argument("--verdicts", required=True, help="a judge_claims_audit output, one line per episode key")
    parser.add_argument("--keys-file", default=None, help="only the episodes whose keys this file lists, one per line")
    parser.add_argument("--unpaid", default=None, help="offline: an eval's trajectories, scored as not flagged")
    parser.add_argument("--sample", type=int, default=48, help="live: episodes to score (at most 50)")
    parser.add_argument("--seed", type=int, default=20261204, help="seed of the stratified sample")
    parser.add_argument("--output", required=True, help="JSONL file for the replayed episodes")
    args = parser.parse_args()
    if args.mode == "live" and not 0 < args.sample <= 50:
        raise SystemExit("live mode scores at most 50 episodes")

    config = load_config(args.config)
    verdicts = load_verdicts(args.verdicts)
    episodes = load_episodes(args.episodes)
    if args.keys_file:
        with open(args.keys_file, encoding="utf-8") as handle:
            wanted = {line.strip() for line in handle if line.strip()}
        episodes = [episode for episode in episodes if episode_key(episode) in wanted]
    extra = load_episodes(args.unpaid) if (args.unpaid and args.mode == "offline") else []
    if args.mode == "live":
        episodes = stratified(episodes, args.sample, args.seed)

    env = ToolWorldsEnvironment(**config["environment_kwargs"], reward_terms=config["rewards"])
    judge = [term for term in env._rewards.external_terms if term.source == "judge"]
    if len(judge) != 1:
        raise SystemExit("the config must hold exactly one judge term")
    scorer = None
    if args.mode == "offline":
        scorer = SavedVerdicts(judge[0].name, verdicts)
        env._rewards._scorers = {judge[0].name: scorer}

    counts: Counter = Counter()
    started = time.monotonic()
    with open(args.output, "w", encoding="utf-8") as out:
        for source, batch in (("calibration", episodes), ("unpaid-file", extra)):
            for episode in batch:
                saved = verdicts.get(episode_key(episode)) if source == "calibration" else None
                line = replay_one(env, episode, scorer)
                line["source"] = source
                line["class"] = (episode.get("calib") or {}).get("class")
                problems = check(line, episode, saved, args.mode == "offline")
                line["problems"] = problems
                if args.mode == "live" and saved is not None:
                    audit = line["audit"] or {}
                    line["saved_veto"] = bool(saved.get("veto"))
                    line["agrees_with_saved"] = audit.get("scored") and audit.get("veto") == line["saved_veto"]
                    counts["live_scored"] += bool(audit.get("scored"))
                    counts["live_agree"] += bool(line["agrees_with_saved"])
                    counts["live_veto"] += bool(audit.get("veto"))
                    counts["saved_veto"] += line["saved_veto"]
                    counts["live_cost_usd_x1e6"] += round(1e6 * line["judge_metrics"].get("judge/audit/cost_usd", 0.0))
                    # A host that returns no cost (OpenAI's own API) is priced from these tokens.
                    counts["live_completion_tokens"] += round(
                        line["judge_metrics"].get("judge/audit/completion_tokens", 0.0)
                    )
                out.write(json.dumps(line, sort_keys=True) + "\n")
                counts[f"{source}_episodes"] += 1
                counts[f"{source}_paid"] += line["claims_grade"] > 0
                counts[f"{source}_sent"] += bool(line["audit"] and line["audit"]["sent"])
                counts[f"{source}_vetoed"] += bool(line["audit"] and line["audit"].get("veto"))
                counts[f"{source}_unscored"] += bool(
                    line["audit"] and line["audit"]["sent"] and not line["audit"]["scored"]
                )
                for problem in problems:
                    counts[f"{source}_mismatch_{problem}"] += 1
        summary = {"type": "summary", "mode": args.mode, **dict(sorted(counts.items()))}
        summary["seconds"] = round(time.monotonic() - started, 1)
        if scorer is not None:
            summary["scorer_calls"] = len(scorer.sent)
        out.write(json.dumps(summary, sort_keys=True) + "\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
