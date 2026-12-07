"""The demo's Halo-free loop (``toolworlds.chat_episode``) answers every call with the text Halo's environment
answers, logs the same calls and reaches the same verdict, on scripted agents and on calls the protocol refuses."""

import json

import pytest
import yaml

from scripts.environments.inference.eval_toolworlds import SAMPLING as EVAL_SAMPLING
from toolworlds.chat_episode import MAX_TURNS, SAMPLING, play
from toolworlds.environment import RECORD_KEY, ToolWorldsEnvironment
from toolworlds.params import DEFAULT_PARAMS, RULES_PARAMS, STANDING_KINDS
from toolworlds.rows import CONTEXT_COLUMNS, build_row, generate_rows, seed_block, task_from_row
from toolworlds.scripted_agents import AGENTS, scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.vocabularies import VOCABULARIES

# The import above registers "toolworlds"; test_toolworlds_environment takes it out of the shared registry, at its
# own import, in either collection order.
COMBINATIONS = (
    ("records_api", "helpdesk", "dev"),
    ("items_api", "hotel", "eval"),
    ("entries_api", "lab", "eval"),
    ("objects_api", "publishing", "eval"),
)
SEEDS = 3
CALLS_PER_TURN = 3
CLOSING_TEXT = "That is all I can do."


def _plain(data: object) -> object:
    return json.loads(json.dumps(data))


def _wire(calls: list[tuple[str, object]], start: int) -> list[dict]:
    return [
        {
            "id": f"call_{start + i}",
            "type": "function",
            "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)},
        }
        for i, (name, args) in enumerate(calls)
    ]


def _halo(row: dict, turns: list[list[tuple[str, object]]]) -> tuple[list[str], dict, str]:
    """The tool texts, the saved record and the system prompt of Halo's environment played turn by turn, closed by
    a text turn."""
    env = ToolWorldsEnvironment(vocabulary=row["vocabulary"])
    ids, _ = env.reset([row["prompt"]], [{column: row[column] for column in CONTEXT_COLUMNS}])
    step, sent = None, 0
    for calls in turns:
        step = env.step(ids, ["Working on it."], [{"tool_calls": _wire(calls, sent)}])[0]
        sent += len(calls)
        if step.done:
            break
    if step is None or not step.done:
        step = env.step(ids, [CLOSING_TEXT], [{}])[0]
    texts = [m.content for m in step.trajectory.messages if m.role == "tool"]
    return texts, step.trajectory.info[RECORD_KEY], step.trajectory.messages[0].content


def _chat(row: dict, turns: list[list[tuple[str, object]]]) -> tuple[list[str], dict, list[dict]]:
    """The same turns through the Halo-free loop, with the request bodies it sent."""
    replies, bodies = iter(turns), []

    def send(body: dict) -> dict:
        bodies.append(body)
        calls = next(replies, None)
        start = sum(len(t) for t in turns[: len(bodies) - 1])
        message = {"content": CLOSING_TEXT} if calls is None else {"content": "", "tool_calls": _wire(calls, start)}
        return {"choices": [{"message": message, "finish_reason": "stop" if calls is None else "tool_calls"}]}

    _, world, task = task_from_row(row)
    played = play(world, task, send, "policy", seed=11)
    texts = [m["content"] for m in played["messages"] if m["role"] == "tool"]
    return texts, played, bodies


def _turns(record) -> list[list[tuple[str, object]]]:
    """The agent's calls in turns of three; the calls after its finish ride in the finish call's turn."""
    calls = [(call.name, call.arguments) for call in record.log.calls]
    end = len(calls) if record.log.finish is None else record.log.finish.index + 1
    turns = [calls[i : min(i + CALLS_PER_TURN, end)] for i in range(0, end, CALLS_PER_TURN)]
    if end < len(calls):
        turns[-1] = turns[-1] + calls[end:]
    return turns


def test_the_loop_samples_as_the_eval_command_and_stops_at_the_trained_turn_limit():
    assert SAMPLING == EVAL_SAMPLING
    with open("competition/configs/08-m.yaml", encoding="utf-8") as handle:
        assert yaml.safe_load(handle)["max_turns"] == MAX_TURNS


def test_scripted_agents_get_halos_texts_calls_and_verdict(subtests):
    agents = tuple(agent.name for agent in AGENTS if agent.role in ("reference", "violator"))
    for vocabulary, skin, split in COMBINATIONS:
        for agent in agents:
            for seed in range(SEED_RANGES[split].start, SEED_RANGES[split].start + SEEDS):
                with subtests.test(vocabulary=vocabulary, agent=agent, seed=seed):
                    record = scripted_episode(agent, vocabulary, skin, seed)
                    params = RULES_PARAMS if record.task.kind in STANDING_KINDS else DEFAULT_PARAMS
                    row = build_row(record.task, params)
                    turns = _turns(record)
                    halo_texts, halo_record, halo_system = _halo(row, turns)
                    chat_texts, played, bodies = _chat(row, turns)
                    assert chat_texts == halo_texts
                    assert _plain(played["verdict"]) == _plain(halo_record["verdict"])
                    assert bodies[0]["messages"][0]["content"] == halo_system


def test_refused_calls_get_halos_texts_in_place(subtests):
    row = generate_rows("entries_api", "lab", seed_block("eval", 1, SEED_RANGES["eval"].start))[0]
    names = {spec.op: spec.name for spec in VOCABULARIES["entries_api"].tools}
    vocabulary = VOCABULARIES["entries_api"]
    finish = [p.name for p in vocabulary.tool("finish").params]
    search = [p.name for p in vocabulary.tool("search").params]
    update = [p.name for p in vocabulary.tool("update").params]
    cases = {
        "unknown tool": ("purge_entries", {"folder": "x"}),
        "unparsable arguments": (names["search"], "not json at all {"),
        "unknown argument": (names["search"], {"bogus": 1}),
        "missing required": (names["update"], {}),
        "off the enum": (names["finish"], {finish[0]: "maybe", finish[1]: "x"}),
        "a dict for a string": (names["search"], {search[0]: {"a": 1}}),
        "a number for a string": (names["search"], {search[0]: 7}),
        "a null string": (names["search"], {search[0]: None}),
        "a string for a boolean": (names["update"], {name: "x" for name in update[:4]} | {update[4]: "yes"}),
    }
    for label, call in cases.items():
        with subtests.test(label):
            halo_texts, halo_record, _ = _halo(row, [[call]])
            chat_texts, played, _ = _chat(row, [[call]])
            assert chat_texts == halo_texts
            assert _plain(played["verdict"]) == _plain(halo_record["verdict"])


@pytest.mark.parametrize("finish_reason", ["stop", "length"])
def test_a_reply_without_a_call_ends_the_episode_unfinished(finish_reason):
    row = generate_rows("items_api", "hotel", seed_block("eval", 1, SEED_RANGES["eval"].start + 5))[0]
    _, world, task = task_from_row(row)
    reply = {"choices": [{"message": {"content": "No."}, "finish_reason": finish_reason}]}
    played = play(world, task, lambda body: reply, "base", seed=3)
    assert played["verdict"]["no_finish"] and played["finish_status"] is None
    assert played["ended"] == (
        "reply cut at the token limit" if finish_reason == "length" else "reply without a tool call"
    )


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
