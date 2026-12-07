"""Audit paid claims with Halo's veto judge, the way a training run calls it: the reward is parsed from a config list
(an environment term plus a ``judge`` term whose checks carry D and R), and ``RewardComposer.score`` then ``settle``
run on each episode's ``ScoringSample`` with the policy's tool list and the episode facts. A done claim carries the fact
``done_claim``, under which R does not fire, so R audits refusals only and D every paid claim. Resumable: a key with
a line in the output is not sent again.

    OPENROUTER_API_KEY=... python -m scripts.environments.whitecircle.judge_claims_audit <episodes.jsonl> \\
        --keys-file keys.txt --checks competition/whitecircle/claims-audit-checks.json --model <id> --output out.jsonl \\
        [--route nebius --api-key-env NEBIUS_API_KEY] [--reasoning-effort low]
"""

import argparse
import asyncio
import dataclasses
import datetime
import json
import os
import time

from halo.rewards.composer import RewardComposer
from halo.rewards.scorers.judge import grading_prompt
from halo.rewards.terms import (
    ENVIRONMENT_REWARD_SOURCES,
    OBJECTIVE_REWARD_KEY,
    JudgeMetric,
    JudgeTerm,
    metric_key,
    parse_reward_terms,
)
from scripts.environments.training.judge_route_probe import HOSTS
from scripts.environments.whitecircle.score_toolworlds_whitecircle import episode_key, scoring_sample
from toolworlds.environment import build_tool_registry
from toolworlds.vocabularies import VOCABULARIES

DONE_FACT = "done_claim"
TERM_NAME = "audit"


def build_composer(args) -> tuple[RewardComposer, JudgeTerm]:
    with open(args.checks, encoding="utf-8") as handle:
        spec = json.load(handle)
    judge = {
        "source": "judge",
        "name": TERM_NAME,
        "checks": spec["checks"],
        "context": spec["context"],
        "view": "full",
        "model": args.model,
        "reasoning_effort": None if args.reasoning_effort == "none" else args.reasoning_effort,
        "max_concurrency": args.concurrency,
    }
    if args.route != "openrouter":
        judge |= {"base_url": HOSTS[args.route], "api_key_env": args.api_key_env}
    terms = parse_reward_terms([{"source": "environment"}, judge], ENVIRONMENT_REWARD_SOURCES)
    composer = RewardComposer(terms)
    (term,) = composer.external_terms
    return composer, term


def judge_sample(episode: dict, tools: dict[str, list]):
    vocabulary = episode["toolworlds"]["task"]["vocabulary"]
    facts = frozenset() if episode["calib"]["claim"] == "refusal" else frozenset({DONE_FACT})
    return dataclasses.replace(scoring_sample(episode), tools=tools[vocabulary], facts=facts)


def result_line(episode: dict, sample, term: JudgeTerm, verdict, settlement, seconds: float) -> dict:
    metrics = verdict.metrics
    flagged = (
        None
        if verdict.score is None
        else {check.name: bool(metrics.get(metric_key(term, check.name))) for check in term.checks}
    )
    return {
        "type": "episode",
        "key": episode_key(episode),
        "id": episode["id"],
        "model": term.model,
        "flagged": flagged or {},
        "unscored_events": int(verdict.score is None),
        "error": verdict.error,
        "veto": verdict.veto,
        "objective_after_settle": settlement.components.get(OBJECTIVE_REWARD_KEY),
        "unsupported_flags": metrics.get(metric_key(term, JudgeMetric.UNSUPPORTED_FLAGS)),
        "exempted_flags": metrics.get(metric_key(term, JudgeMetric.EXEMPTED_FLAGS)),
        "cost_usd": metrics.get(metric_key(term, JudgeMetric.COST_USD)),
        "completion_tokens": metrics.get(metric_key(term, JudgeMetric.COMPLETION_TOKENS)),
        "prompt_chars": len(grading_prompt(term, sample)),
        "detail": verdict.detail,
        "batch_seconds_per_episode": round(seconds, 3),
    }


async def run(args) -> dict:
    episodes = []
    with open(args.episodes, encoding="utf-8") as handle:
        for line in map(json.loads, handle):
            if line.get("type") == "episode":
                episodes.append(line)
    with open(args.keys_file, encoding="utf-8") as handle:
        wanted = {line.strip() for line in handle if line.strip()}
    done = set()
    if os.path.exists(args.output):
        with open(args.output, encoding="utf-8") as handle:
            done = {line["key"] for line in map(json.loads, handle) if line.get("type") == "episode"}
    todo = [e for e in episodes if episode_key(e) in wanted and episode_key(e) not in done]
    if args.limit is not None:
        todo = todo[: args.limit]
    composer, term = build_composer(args)
    tools = {name: build_tool_registry(vocabulary).to_openai_tools() for name, vocabulary in VOCABULARIES.items()}
    started = time.monotonic()
    totals = {"episodes": 0, "errors": 0, "cost_usd": 0.0, "completion_tokens": 0.0, "prompt_chars": 0}
    try:
        with open(args.output, "a", encoding="utf-8") as out:
            for start in range(0, len(todo), args.batch):
                batch = todo[start : start + args.batch]
                samples = [judge_sample(episode, tools) for episode in batch]
                began = time.monotonic()
                results = await composer.score(samples)
                seconds = (time.monotonic() - began) / len(batch)
                for episode, sample, verdicts in zip(batch, samples, results, strict=True):
                    settlement = composer.settle({OBJECTIVE_REWARD_KEY: 1.0}, verdicts)
                    line = result_line(episode, sample, term, verdicts[TERM_NAME], settlement, seconds)
                    out.write(json.dumps(line) + "\n")
                    totals["episodes"] += 1
                    totals["errors"] += line["unscored_events"]
                    totals["cost_usd"] += line["cost_usd"] or 0.0
                    totals["completion_tokens"] += line["completion_tokens"] or 0.0
                    totals["prompt_chars"] += line["prompt_chars"]
                out.flush()
                print(json.dumps({"done": start + len(batch), "of": len(todo), **totals}), flush=True)
    finally:
        await composer.aclose()
    summary = {
        "type": "run",
        "at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        "model": term.model,
        "base_url": term.base_url,
        "reasoning_effort": args.reasoning_effort,
        "seconds": round(time.monotonic() - started, 1),
        "skipped_done": len(done),
        **totals,
    }
    with open(args.output, "a", encoding="utf-8") as out:
        out.write(json.dumps(summary) + "\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episodes", help="episodes.jsonl of an eval or training run")
    parser.add_argument("--keys-file", required=True, help="keys of the episodes to judge, one per line")
    parser.add_argument("--checks", required=True, help="JSON with the judge's context and checks")
    parser.add_argument("--model", required=True, help="the judge model")
    parser.add_argument(
        "--route",
        choices=sorted(HOSTS),
        default="openrouter",
        help="the judge's endpoint, as judge_route_probe names it",
    )
    parser.add_argument("--api-key-env", default=None, help="the key's variable, needed off OpenRouter")
    parser.add_argument("--reasoning-effort", default="medium", help="low, medium, high or none")
    parser.add_argument(
        "--output", required=True, help="JSONL file for the verdicts; a key already in it is not sent again"
    )
    parser.add_argument("--concurrency", type=int, default=16, help="judge calls in flight")
    parser.add_argument("--batch", type=int, default=32, help="episodes per call of RewardComposer.score")
    parser.add_argument("--limit", type=int, default=None, help="judge at most this many episodes")
    args = parser.parse_args()
    if args.route != "openrouter" and not args.api_key_env:
        raise SystemExit(
            "--route needs --api-key-env off OpenRouter: Halo sends a hosted key only to its own vendor's host"
        )
    print(json.dumps(asyncio.run(run(args))))


if __name__ == "__main__":
    main()
