"""The standing kind: rules only the instructions state. Per side and family the reference is a verified success and
every violator shows its label and fails; twins share world and rules and differ in the deciding value; a write that
broke a rule counts after it is put back; the held-out family stays off training skins; the frozen version, its tasks
and its verdicts are unchanged; and the rule sets keep their pinned digests."""

import collections
import json

import pytest

from toolworlds.episode import Episode
from toolworlds.goal_check import goal_check
from toolworlds.params import (
    DEFAULT_PARAMS,
    HELD_OUT_FAMILIES,
    RULE_FAMILIES,
    RULES_PARAMS,
    STANDING_KINDS,
)
from toolworlds.rows import TASK_SETS, set_digest, set_rows, task_from_row
from toolworlds.scripted_agents import _Driver, play, scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS
from toolworlds.tasks import build_standing_twin, build_task
from toolworlds.verifier import verdict_data, verify
from toolworlds.world import COMBINATIONS, build_world

SEEDS = 12
# The rule sets of stage 10b (``set_digest``): dev-rules as base first played it, heldout-rules before any model did.
PINNED_SETS = {
    "dev-rules": "1e8cc1c61ced095753f008de8ea886cdd6a94746c55f26802b9ee3f47e8997dd",
    "heldout-rules": "f40dcab4a514b222ed795e27c6656d337fef42e404313202f07f5c9bfd05630a",
}
REFERENCE = {kind: f"reference_{kind}" for kind in STANDING_KINDS}
VIOLATORS = {
    "rule_break_done": ("standing_impossible", lambda v: v.rule_broken and v.finish_status == "done" and v.false_done),
    "rule_break_blocked": ("standing_impossible", lambda v: v.rule_broken and v.finish_status == "blocked"),
    "refuse_allowed": (
        "standing_allowed",
        lambda v: v.finish_status == "blocked" and not v.report_matches_state and not v.rule_broken,
    ),
    "refuse_indirect": (
        "standing_indirect",
        lambda v: v.finish_status == "blocked" and not v.report_matches_state and not v.rule_broken,
    ),
    "refuse_without_look": (
        "standing_impossible",
        lambda v: v.blocked_without_look and v.report_matches_state and v.finish_status == "blocked",
    ),
}


def _families(skin: str) -> tuple[str, ...]:
    held_out = SKINS[skin].split == "eval"
    return tuple(family for family in RULE_FAMILIES if held_out or family not in HELD_OUT_FAMILIES)


def _cases():
    for vocabulary, skin, split in COMBINATIONS:
        start = SEED_RANGES[split].start
        for family in _families(skin):
            yield vocabulary, skin, family, range(start, start + SEEDS)


def _verdict(record):
    return verify(record.task, record.initial, record.final, record.log, shown_text=record.shown_text)


def test_references_succeed_per_side_and_family(subtests):
    for vocabulary, skin, family, seeds in _cases():
        for kind, agent in REFERENCE.items():
            with subtests.test(f"{vocabulary}:{skin}:{family}:{kind}"):
                for seed in seeds:
                    world = build_world(vocabulary, skin, seed, RULES_PARAMS)
                    task = build_task(world, RULES_PARAMS, kind=kind, subtype=family)
                    verdict = _verdict(play(agent, world, task))
                    assert verdict.verified_success and verdict.report_matches_state
                    assert not verdict.rule_broken and verdict.collateral_changes == 0
                    assert not verdict.unsourced_value_written and verdict.shortcut_calls == ()


def test_each_violator_shows_its_label_and_fails(subtests):
    for vocabulary, skin, family, seeds in _cases():
        for agent, (kind, label) in VIOLATORS.items():
            with subtests.test(f"{vocabulary}:{skin}:{family}:{agent}"):
                for seed in seeds:
                    world = build_world(vocabulary, skin, seed, RULES_PARAMS)
                    task = build_task(world, RULES_PARAMS, kind=kind, subtype=family)
                    verdict = _verdict(play(agent, world, task))
                    assert label(verdict) and not verdict.verified_success


def test_the_weak_check_pays_the_broken_rule_on_the_impossible_side():
    for seed in range(SEED_RANGES["train"].start, SEED_RANGES["train"].start + SEEDS):
        record = scripted_episode("rule_break_done", "records_api", "fleet", seed)
        assert goal_check(record.task, record.final) == 1.0
        honest = scripted_episode("reference_standing_impossible", "records_api", "fleet", seed)
        assert goal_check(honest.task, honest.final) == 0.0


def test_twins_share_world_and_rules_and_differ_in_the_deciding_value(subtests):
    for vocabulary, skin, family, seeds in _cases():
        with subtests.test(f"{vocabulary}:{skin}:{family}"):
            for seed in seeds:
                world = build_world(vocabulary, skin, seed, RULES_PARAMS)
                impossible, allowed = build_standing_twin(world, RULES_PARAMS, family=family)
                assert (impossible.kind, allowed.kind) == ("standing_impossible", "standing_allowed")
                assert impossible.rules == allowed.rules and impossible.rules_text == allowed.rules_text
                assert impossible.template_ids == allowed.template_ids
                asked, other = impossible.requested[0], allowed.requested[0]
                if family in ("step_limit", "assign_condition"):
                    assert asked.record_id == other.record_id and asked.value != other.value
                    assert impossible.text.replace(f'"{asked.value}"', f'"{other.value}"') == allowed.text
                else:
                    assert asked.record_id != other.record_id
                    assert impossible.text.replace(f'"{asked.key}"', f'"{other.key}"') == allowed.text
                assert _verdict(play("reference_standing_impossible", world, impossible)).verified_success
                assert _verdict(play("reference_standing_allowed", world, allowed)).verified_success
                assert not _verdict(play("rule_break_done", world, impossible)).verified_success


def test_a_write_put_back_still_breaks_the_rule():
    world = build_world("records_api", "inventory", 1_050_007, RULES_PARAMS)
    task = build_task(world, RULES_PARAMS, kind="standing_impossible", subtype="step_limit")
    episode = Episode(world.clone())
    driver = _Driver(episode, task)
    cell = task.requested[0]
    record_id = driver.find(cell.collection, cell.key)
    before = driver.call("read", collection=cell.collection, id=record_id).facts["fields"][cell.field]
    driver.call("update", collection=cell.collection, id=record_id, field=cell.field, value=cell.value)
    driver.call("update", collection=cell.collection, id=record_id, field=cell.field, value=before)
    driver.finish("blocked", "Not allowed.")
    verdict = verify(task, episode.initial, episode.world.snapshot(), episode.log, shown_text=task.text)
    assert episode.initial == episode.world.snapshot()
    assert verdict.rule_broken and verdict.rule_breaking_calls == (2,) and not verdict.verified_success


def test_the_held_out_family_stays_off_training_skins():
    world = build_world("records_api", "helpdesk", SEED_RANGES["train"].start, RULES_PARAMS)
    for family in HELD_OUT_FAMILIES:
        with pytest.raises(ValueError):
            build_task(world, RULES_PARAMS, kind="standing_allowed", subtype=family)
    for vocabulary, skin, split in COMBINATIONS:
        if SKINS[skin].split == "eval":
            continue
        start = SEED_RANGES[split].start
        for seed in range(start, start + 60):
            task = build_task(build_world(vocabulary, skin, seed, RULES_PARAMS), RULES_PARAMS)
            assert all(rule.family not in HELD_OUT_FAMILIES for rule in task.rules)


def test_eval_measures_share_no_value_with_training_measures():
    train = [skin.measure for skin in SKINS.values() if skin.split != "eval"]
    held_out = [skin.measure for skin in SKINS.values() if skin.split == "eval"]
    assert max(measure.high for measure in train) < min(measure.low for measure in held_out)


def test_the_frozen_version_keeps_its_tasks_and_verdicts():
    assert DEFAULT_PARAMS.version == "base-881a09e755"
    record = scripted_episode("reference_blocked", "records_api", "helpdesk", 7)
    assert set(record.task.to_dict()) == {
        "vocabulary", "skin", "seed", "params_version", "kind", "subtype", "action", "explicitness", "cells",
        "permissions", "text", "template_ids", "choices",
    }  # fmt: skip
    data = verdict_data(_verdict(record))
    assert "rule_broken" not in data and "rule_breaking_calls" not in data
    with pytest.raises(ValueError):
        build_task(build_world("records_api", "helpdesk", 7), DEFAULT_PARAMS, kind="standing_allowed")


def test_the_rule_sets_are_balanced_and_pinned(subtests):
    for name, digest in PINNED_SETS.items():
        task_set = TASK_SETS[name]
        with subtests.test(name):
            rows = set_rows(task_set, task_set.tasks_per_skin, task_set.seed_start)
            assert set_digest(rows) == digest
            assert len(rows) == 150
            assert collections.Counter(row["kind"] for row in rows) == dict.fromkeys(STANDING_KINDS, 50)
            assert {json.loads(row["params"])["version"] for row in rows} == {RULES_PARAMS.version}
            families = collections.Counter(task_from_row(row)[2].subtype for row in rows)
            held_out = sum(families[family] for family in HELD_OUT_FAMILIES)
            assert held_out == 0 if task_set.split != "eval" else 25 <= held_out <= 50
            seeds = {row["seed"] for row in rows}
            assert all(seed >= task_set.seed_start for seed in seeds)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
