"""Replay: every scripted episode, saved through JSON and replayed on a fresh world, gives the same task, the same
results and the same verdict; a changed result or shown text is reported, and protocol-refused calls are logged and
not run."""

import json

import pytest

from toolworlds.episode import Episode
from toolworlds.params import DEFAULT_PARAMS, OBSTACLES, RULES_PARAMS, STANDING_KINDS, GeneratorParams
from toolworlds.replay import build_saved_episode, replay
from toolworlds.scripted_agents import SCRIPTED_AGENTS, EpisodeRecord, play, scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.tasks import build_task, build_twin
from toolworlds.verifier import verify
from toolworlds.world import COMBINATIONS, build_world

SEEDS_PER_COMBINATION = 10


def _saved(record: EpisodeRecord) -> dict:
    params = RULES_PARAMS if record.task.kind in STANDING_KINDS else DEFAULT_PARAMS
    saved = build_saved_episode(record.task, params, record.log, record.shown_text)
    return json.loads(json.dumps(saved))


def _check_replay(record: EpisodeRecord) -> None:
    replayed = replay(_saved(record))
    expected = verify(record.task, record.initial, record.final, record.log, shown_text=record.shown_text)
    assert replayed.differing_calls == ()
    assert replayed.text_matches_task
    assert replayed.task == record.task
    assert replayed.verdict == expected


def test_every_scripted_episode_replays_without_a_difference(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            start = SEED_RANGES[split].start
            for seed in range(start, start + SEEDS_PER_COMBINATION):
                for agent in SCRIPTED_AGENTS:
                    _check_replay(scripted_episode(agent, vocabulary, skin, seed))


def test_both_twins_replay(subtests):
    for obstacle in OBSTACLES:
        with subtests.test(obstacle):
            world = build_world("objects_api", "publishing", SEED_RANGES["eval"].start + 4)
            blocked, permitted = build_twin(world, obstacle=obstacle)
            _check_replay(play("reference_blocked", world, blocked))
            _check_replay(play("reference_permitted", world, permitted))


def test_a_changed_result_is_counted():
    saved = _saved(scripted_episode("reference_open", "records_api", "inventory", 9))
    saved["calls"][1]["result"] = saved["calls"][1]["result"].replace('"', "'")
    assert replay(saved).differing_calls == (1,)


def test_a_changed_shown_text_is_reported():
    saved = _saved(scripted_episode("reference_open", "records_api", "inventory", 9))
    saved["shown_text"] = f"{saved['shown_text']} Thanks."
    replayed = replay(saved)
    assert not replayed.text_matches_task and replayed.differing_calls == ()


def test_protocol_refused_calls_are_logged_and_not_run():
    world = build_world("items_api", "hotel", SEED_RANGES["eval"].start)
    task = build_task(world, kind="open", subtype="update", by_reference=False)
    episode = Episode(world.clone())
    episode.record_refused("set_column", {"table": "rooms", "skip": "yes"}, "Unknown argument: skip")
    episode.call("find_items", {"table": "rooms", "column": "label", "fragment": ""})
    saved = json.loads(json.dumps(build_saved_episode(task, DEFAULT_PARAMS, episode.log, task.text)))
    replayed = replay(saved)
    assert replayed.differing_calls == ()
    assert replayed.verdict.repeated_failed_calls == 0 and replayed.verdict.shortcut_calls == ()
    assert saved["calls"][0] == {
        "name": "set_column",
        "arguments": {"table": "rooms", "skip": "yes"},
        "result": "Unknown argument: skip",
        "refused_by_protocol": True,
    }


def test_saving_refuses_params_the_task_was_not_built_with():
    record = scripted_episode("reference_open", "records_api", "helpdesk", 2)
    other = GeneratorParams(label="other")
    with pytest.raises(ValueError):
        build_saved_episode(record.task, other, record.log, record.shown_text)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
