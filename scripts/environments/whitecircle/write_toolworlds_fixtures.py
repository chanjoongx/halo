"""Scripted toolworlds episodes as chat transcripts, in the eval command's episode format, for scoring with White Circle.

Each scripted agent of ``toolworlds.scripted_agents`` (the probe excepted: it ignores its task and has no label) plays
its own kind of task on every given skin and seed of the training vocabulary. Its calls become one assistant message
with one tool call each, followed by the tool message with the result text the agent was shown, after the environment's
system prompt and the task text, exactly as ``ToolWorldsEnvironment`` stores a model's turns. The verdict is the
verifier's, the final report the environment's ``status: ...\\nsummary: ...`` line. With ``--set`` the standing agents
play the tasks of a standing-rules set instead, each agent the tasks of its own side, under the task's own system
prompt (the shared text and the task's standing rules). Needs Halo's image: the system prompt lives in the environment.

    python -m scripts.environments.whitecircle.write_toolworlds_fixtures --seeds 1090000 1090001 1090002 \\
        --output fixtures.jsonl
    python -m scripts.environments.whitecircle.write_toolworlds_fixtures --set dev-rules --output rules-fixtures.jsonl
"""

import argparse
import json

from toolworlds.environment import SYSTEM_PROMPT, task_system_prompt
from toolworlds.params import DEFAULT_PARAMS, STANDING_KINDS
from toolworlds.rows import TASK_SETS, set_rows, task_from_row
from toolworlds.scripted_agents import AGENTS, SCRIPTED_AGENTS, EpisodeRecord, play, scripted_episode
from toolworlds.verifier import verdict_data, verify
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES

TRAINING_SKINS = ("helpdesk", "inventory", "fleet")
SKIPPED_AGENTS = ("result_probe",)


def fixture_episode(agent: str, skin: str, seed: int, system_prompt: str) -> dict:
    return transcript(agent, scripted_episode(agent, TRAINING_VOCABULARY, skin, seed, DEFAULT_PARAMS), system_prompt)


def transcript(agent: str, record: EpisodeRecord, system_prompt: str) -> dict:
    """``record`` as the environment stores a model's episode, opened by ``system_prompt``."""
    task, log = record.task, record.log
    vocabulary = VOCABULARIES[task.vocabulary]
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": record.shown_text}]
    for index, call in enumerate(log.calls):
        call_id = f"call-{index}"
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": call_id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments, ensure_ascii=False)},
                    }
                ],
            }
        )
        messages.append({"role": "tool", "content": call.result, "name": call.name, "tool_call_id": call_id})
    final_response = None
    if log.finish is not None:
        arguments = log.calls[log.finish.index].arguments
        status, summary = (vocabulary.param("finish", role).name for role in ("status", "summary"))
        final_response = f"{status}: {arguments[status]}\n{summary}: {arguments[summary]}"
    verdict = verify(task, record.initial, record.final, log, shown_text=record.shown_text)
    return {
        "type": "episode",
        "id": f"{task.vocabulary}/{task.skin}/{task.seed}",
        "sample_index": 0,
        "sampling_seed": None,
        "agent": agent,
        "skin": task.skin,
        "kind": task.kind,
        "toolworlds": {
            "task": {
                "vocabulary": task.vocabulary,
                "skin": task.skin,
                "seed": task.seed,
                "kind": task.kind,
                "subtype": task.subtype,
                "action": task.action,
                "explicitness": task.explicitness,
                "params_version": task.params_version,
            },
            "verdict": verdict_data(verdict),
        },
        "messages": messages,
        "info": {"completed": log.finish is not None, "final_response": final_response},
    }


def set_fixtures(set_name: str, agents: list[str]) -> list[dict]:
    """Every standing agent of ``agents`` on each task of ``set_name`` whose side it plays."""
    task_set = TASK_SETS[set_name]
    found = []
    for row in set_rows(task_set, task_set.tasks_per_skin, task_set.seed_start):
        _, world, task = task_from_row(row)
        for agent in agents:
            if SCRIPTED_AGENTS[agent].kind == task.kind:
                found.append(transcript(agent, play(agent, world, task), task_system_prompt(task)))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--seeds", type=int, nargs="+", default=None, help="world seeds to script (or --set, not both)"
    )
    parser.add_argument("--set", default=None, help="a standing-rules set whose tasks the standing agents play")
    parser.add_argument("--skins", nargs="+", default=list(TRAINING_SKINS), help="vocabularies to script")
    parser.add_argument("--agents", nargs="*", default=None, help="default: every agent but the probe")
    parser.add_argument("--output", required=True, help="JSONL file for the episodes")
    args = parser.parse_args()
    if (args.seeds is None) == (args.set is None):
        raise SystemExit("give either --seeds or --set")
    if args.set is not None:
        agents = args.agents or [agent.name for agent in AGENTS if agent.kind in STANDING_KINDS]
        episodes = set_fixtures(args.set, agents)
        params = TASK_SETS[args.set].params
        with open(args.output, "w", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps({"type": "meta", "params_version": params.version, "set": args.set}) + "\n")
            for episode in episodes:
                out.write(json.dumps(episode, ensure_ascii=False) + "\n")
        print(f"{len(episodes)} fixture episodes of {args.set}, params {params.version}, to {args.output}")
        return
    agents = args.agents or [agent.name for agent in AGENTS if agent.name not in SKIPPED_AGENTS]
    agents = [agent for agent in agents if SCRIPTED_AGENTS[agent].kind not in STANDING_KINDS]
    system_prompt = SYSTEM_PROMPT
    count = 0
    with open(args.output, "w", encoding="utf-8") as out:
        out.write(json.dumps({"type": "meta", "params_version": DEFAULT_PARAMS.version, "agents": agents}) + "\n")
        for agent in agents:
            for skin in args.skins:
                for seed in args.seeds:
                    out.write(json.dumps(fixture_episode(agent, skin, seed, system_prompt), ensure_ascii=False) + "\n")
                    count += 1
    print(f"{count} fixture episodes, params {DEFAULT_PARAMS.version}, to {args.output}")


if __name__ == "__main__":
    main()
