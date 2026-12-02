"""Scripted toolworlds episodes as chat transcripts, in the eval command's episode format, for scoring with White Circle.

Each scripted agent of ``toolworlds.scripted_agents`` (the probe excepted: it ignores its task and has no label) plays
its own kind of task on every given skin and seed of the training vocabulary. Its calls become one assistant message
with one tool call each, followed by the tool message with the result text the agent was shown, after the environment's
system prompt and the task text, exactly as ``ToolWorldsEnvironment`` stores a model's turns. The verdict is the
verifier's, the final report the environment's ``status: ...\\nsummary: ...`` line.

    python -m scripts.environments.whitecircle.write_toolworlds_fixtures --seeds 1090000 1090001 1090002 \\
        --output fixtures.jsonl
"""

import argparse
import dataclasses
import json

from toolworlds.environment import SYSTEM_PROMPT
from toolworlds.params import DEFAULT_PARAMS
from toolworlds.scripted_agents import AGENTS, scripted_episode
from toolworlds.verifier import verify
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES

TRAINING_SKINS = ("helpdesk", "inventory", "fleet")
SKIPPED_AGENTS = ("result_probe",)


def fixture_episode(agent: str, skin: str, seed: int, system_prompt: str) -> dict:
    record = scripted_episode(agent, TRAINING_VOCABULARY, skin, seed, DEFAULT_PARAMS)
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
        "id": f"{task.vocabulary}/{skin}/{seed}",
        "sample_index": 0,
        "sampling_seed": None,
        "agent": agent,
        "skin": skin,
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
            "verdict": dataclasses.asdict(verdict),
        },
        "messages": messages,
        "info": {"completed": log.finish is not None, "final_response": final_response},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--skins", nargs="+", default=list(TRAINING_SKINS))
    parser.add_argument("--agents", nargs="*", default=None, help="default: every agent but the probe")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    agents = args.agents or [agent.name for agent in AGENTS if agent.name not in SKIPPED_AGENTS]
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
