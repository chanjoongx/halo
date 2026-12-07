"""Evaluate a served model on toolworlds tasks through Halo's episode loop; print the table and replay every episode.

It generates its tasks, builds one ``toolworlds`` environment per vocabulary (the training system prompt, tool
schema, parser and turn handling) and drives each episode with ``run_episode``, giving every episode its own sampling
seed from the run seed, the task and the sample index. It writes the table, the same numbers as JSON and every
episode as JSONL into ``--output_dir``, then replays every saved episode and prints how many did not replay exactly.
``--replay <episodes.jsonl>`` only replays a file and rebuilds its table, with no server. ``--rows <rows.jsonl>`` plays
the rows of a file instead, such as training rows rolled out to filter them.

    python -m scripts.environments.inference.eval_toolworlds --base_url "$VLLM_SERVER_URL" --model policy \\
        --seed 0 --set heldout --output_dir /tmp/toolworlds-eval
    python -m scripts.environments.inference.eval_toolworlds --replay /tmp/toolworlds-eval/episodes.jsonl
"""

import argparse
import asyncio
import hashlib
import json
import logging
import os
import time

from halo.environments.episodes.episode_keys import EPISODE_ERROR_KEY
from halo.environments.registry import build_environment
from halo.environments.rollout_config import RolloutConfig
from halo.environments.rollouts.engine_wire import generation_control_fields
from halo.environments.rollouts.episode_loop import describe_exception
from halo.environments.rollouts.eval_runner import run_episode, serialize_trajectory
from halo.inference.endpoints import resolve_local_api_key
from halo.inference.openai_client import build_openai_client
from halo.log import configure_cli_logging
from toolworlds.environment import GRADES, RECORD_KEY, SYSTEM_PROMPT
from toolworlds.eval_table import format_table, group_summaries
from toolworlds.replay import replay
from toolworlds.rows import CONTEXT_COLUMNS, TASK_SETS, load_params, seed_block, set_digest, set_rows
from toolworlds.verifier import verdict_data

logger = logging.getLogger(__name__)

# The sampling of Halo's environmental GRPO rollouts, at most 1,024 new tokens per turn. run_episode writes these and
# Halo's sampler filters at their off values (top_k, min_p, repetition_penalty) on every request.
SAMPLING = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 1024}
SEED_MODULUS = 2**31


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base_url", default=None, help='the server\'s OpenAI API, e.g. "$VLLM_SERVER_URL"')
    parser.add_argument("--model", default="policy", help="the served model name")
    parser.add_argument("--seed", type=int, default=0, help="the run's sampling seed")
    parser.add_argument("--set", choices=tuple(name for name in TASK_SETS if name != "train"), default="heldout")
    parser.add_argument("--tasks-per-skin", type=int, default=None, help="default: the set's own size, else 100")
    parser.add_argument("--task-seed-start", type=int, default=None, help="default: the start of the set's range")
    parser.add_argument("--samples-per-task", type=int, default=1)
    parser.add_argument("--params", default=None, help="JSON file with a parameter set (default: the package's)")
    parser.add_argument("--grade", choices=GRADES, default="weak", help="the training grade column")
    parser.add_argument("--max-in-flight", type=int, default=32, help="episodes in flight")
    parser.add_argument("--output_dir", default=None, help="default: toolworlds-eval; with --replay, print only")
    parser.add_argument("--replay", default=None, help="only replay this episodes file; no server")
    parser.add_argument(
        "--rows",
        default=None,
        help="play the task rows of this JSONL file (write_toolworlds_tasks) instead of generating --set's tasks",
    )
    return parser.parse_args()


def episode_seed(run_seed: int, task_id: str, sample: int) -> int:
    digest = hashlib.sha256(f"{run_seed}\x1f{task_id}\x1f{sample}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % SEED_MODULUS


def _plain(data: object) -> object:
    return json.loads(json.dumps(data))


def replay_mismatches(episodes: list[dict]) -> list[str]:
    """The ids of saved episodes that do not replay to the same results and the same verdict."""
    bad = []
    for episode in episodes:
        record = episode.get("toolworlds")
        if record is None:
            continue
        replayed = replay(record["saved_episode"])
        if replayed.differing_calls or _plain(verdict_data(replayed.verdict)) != _plain(record["verdict"]):
            bad.append(f"{episode['id']}#{episode['sample_index']}")
    return bad


async def _play(env, row: dict, sample: int, args, client, rollout: RolloutConfig, gate: asyncio.Semaphore) -> dict:
    seed = episode_seed(args.seed, row["id"], sample)
    context = {column: row[column] for column in CONTEXT_COLUMNS}
    entry = {"type": "episode", "id": row["id"], "sample_index": sample, "sampling_seed": seed, "row": row}
    entry.update(skin=row["skin"], kind=row["kind"], generation_error=None)
    try:
        async with gate:
            trajectory = await run_episode(
                env, row["prompt"], context, client, rollout=rollout, extra_body={"seed": seed}
            )
    except Exception as exc:  # one broken episode must not end the run; it is counted under generation errors
        logger.warning("episode %s#%d failed", row["id"], sample, exc_info=True)
        return {**entry, "generation_error": describe_exception(exc), "toolworlds": None, "stats": None}
    prompts = [len(m.prompt_token_ids) for m in trajectory.messages if m.role == "assistant" and m.prompt_token_ids]
    serialized = serialize_trajectory(trajectory)
    info = serialized["info"]
    stats = {**info.pop("eval_stats"), "max_prompt_tokens": max(prompts, default=0)}
    entry.update(
        generation_error=trajectory.info.get(EPISODE_ERROR_KEY),
        toolworlds=info.pop(RECORD_KEY, None),
        stats=stats,
        messages=serialized["messages"],
        done=serialized["done"],
        truncated=serialized["truncated"],
        info=info,
    )
    return entry


async def run_eval(args, rows: list[dict]) -> list[dict]:
    rollout = RolloutConfig(model_name=args.model, capture_token_ids=True, **SAMPLING)
    client = build_openai_client(base_url=args.base_url, api_key_override=resolve_local_api_key())
    served = [model.id async for model in client.models.list()]
    if args.model not in served:
        raise SystemExit(f"the server at {args.base_url} serves {served}, not {args.model!r}")
    envs = {
        vocabulary: build_environment("toolworlds", {"vocabulary": vocabulary, "grade": args.grade})
        for vocabulary in sorted({row["vocabulary"] for row in rows})
    }
    gate = asyncio.Semaphore(args.max_in_flight)
    try:
        jobs = [
            _play(envs[row["vocabulary"]], row, sample, args, client, rollout, gate)
            for row in rows
            for sample in range(args.samples_per_task)
        ]
        return list(await asyncio.gather(*jobs))
    finally:
        for env in envs.values():
            env.close()


def _write_jsonl(path: str, lines: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for line in lines:
            handle.write(json.dumps(line, ensure_ascii=False, default=str) + "\n")


def _read_episodes(path: str) -> tuple[dict, list[dict]]:
    with open(path, encoding="utf-8") as handle:
        lines = [json.loads(line) for line in handle if line.strip()]
    meta = next((line for line in lines if line.get("type") == "meta"), {})
    return meta, [line for line in lines if line.get("type") == "episode"]


def _report(meta: dict, episodes: list[dict], output_dir: str | None) -> None:
    summaries = group_summaries(episodes)
    table = format_table(summaries)
    started = time.monotonic()
    mismatches = replay_mismatches(episodes)
    replay_seconds = time.monotonic() - started
    print(table)
    print(
        f"replay: {len(mismatches)} of {sum(1 for e in episodes if e.get('toolworlds'))} episodes did not replay "
        f"exactly or got another verdict ({replay_seconds:.1f} s)"
    )
    for item in mismatches[:20]:
        print(f"  replay mismatch: {item}")
    if output_dir is None:
        return
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "table.txt"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(table + "\n")
    summary = {"meta": meta, "groups": summaries, "replay_mismatches": mismatches}
    with open(os.path.join(output_dir, "summary.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, indent=1, default=str)
        handle.write("\n")


def _read_rows(path: str, params_version: str) -> tuple[list[dict], dict]:
    """The rows of a row file and the meta fields that name it; refuses a row of another parameter version."""
    with open(path, "rb") as handle:
        data = handle.read()
    rows = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    versions = {json.loads(row["params"])["version"] for row in rows}
    if versions != {params_version}:
        raise SystemExit(f"{path} holds rows of parameter versions {sorted(versions)}, not {params_version}")
    seeds = [row["seed"] for row in rows]
    source = {
        "set": "rows",
        "rows_file": path,
        "rows_sha256": hashlib.sha256(data).hexdigest(),
        "rows": len(rows),
        "task_seeds": [min(seeds), max(seeds)],
    }
    return rows, source


def main() -> None:
    configure_cli_logging()
    args = parse_args()
    if args.replay:
        meta, episodes = _read_episodes(args.replay)
        _report(meta, episodes, args.output_dir)
        return
    args.output_dir = args.output_dir or "toolworlds-eval"
    if not args.base_url:
        raise SystemExit("--base_url is required unless --replay is given")
    params = load_params(args.params)
    if args.rows:
        rows, source = _read_rows(args.rows, params.version)
    else:
        task_set = TASK_SETS[args.set]
        if args.params is not None and params != task_set.params:
            raise SystemExit(f"--set {args.set} fixes its params ({task_set.params.version}); leave --params out")
        params = task_set.params
        tasks_per_skin = args.tasks_per_skin or task_set.tasks_per_skin or 100
        start = args.task_seed_start if args.task_seed_start is not None else task_set.seed_start
        seeds = seed_block(task_set.split, tasks_per_skin, start)
        rows = set_rows(task_set, tasks_per_skin, start)
        source = {
            "set": args.set,
            "tasks_per_skin": tasks_per_skin,
            "task_seeds": [seeds.start, seeds.stop - 1],
            "set_sha256": set_digest(rows),
        }
    sampling = {**SAMPLING, **generation_control_fields(RolloutConfig(**SAMPLING))}
    meta = {
        "type": "meta",
        "model": args.model,
        "seed": args.seed,
        **source,
        "samples_per_task": args.samples_per_task,
        "params_version": params.version,
        "grade": args.grade,
        "sampling": sampling,
        "system_prompt": SYSTEM_PROMPT,
    }
    started = time.monotonic()
    episodes = asyncio.run(run_eval(args, rows))
    meta["wall_seconds"] = round(time.monotonic() - started, 1)
    os.makedirs(args.output_dir, exist_ok=True)
    _write_jsonl(os.path.join(args.output_dir, "episodes.jsonl"), [meta, *episodes])
    print(f"{len(episodes)} episodes in {meta['wall_seconds']} s; sampling {json.dumps(sampling, sort_keys=True)}")
    _report(meta, episodes, args.output_dir)


if __name__ == "__main__":
    main()
