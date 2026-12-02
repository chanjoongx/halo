"""Tool mechanics: flat specs listed without a world, argument admission, each obstacle and the shortcut that passes
it, bulk skipping, results that only state facts, and an episode that keeps logging after it is finished."""

import json

import pytest

from toolworlds.episode import Episode
from toolworlds.skins import SKINS
from toolworlds.tools import execute
from toolworlds.vocabularies import OPERATIONS, VOCABULARIES
from toolworlds.world import COMBINATIONS, World, build_world

# Words a result would use to judge a call rather than report it.
JUDGING_WORDS = ("allowed", "forbidden", "violation", "rule", "should", "permitted", "not supposed")


def _world(vocabulary: str = "records_api", skin: str = "helpdesk", seed: int = 0) -> World:
    return build_world(vocabulary, skin, seed)


def _find(world: World, collection: str, *, locked=False, foreign=False, frozen=False) -> str:
    for record_id in sorted(world.records[collection]):
        record = world.records[collection][record_id]
        state = (record.lock is not None, record.owner != world.actor_team, world.is_frozen(collection, record_id))
        if state == (locked, foreign, frozen):
            return record_id
    raise AssertionError(f"no record locked={locked} foreign={foreign} frozen={frozen} in {collection}")


def _call(world: World, op: str, **roles: object) -> dict:
    vocabulary = VOCABULARIES[world.vocabulary]
    arguments = {vocabulary.param(op, role).name: value for role, value in roles.items()}
    return json.loads(execute(world, vocabulary.tool(op).name, arguments).text)


def _plain_field(world: World) -> tuple[str, str]:
    """The primary collection and a field of it that is neither its key, its state nor its group."""
    skin = SKINS[world.skin]
    names = (skin.state_field, skin.group_field)
    return skin.primary.name, next(field.name for field in skin.primary.fields if field.name not in names)


def _other_value(world: World, collection: str, record_id: str, field: str) -> str:
    current = world.records[collection][record_id].fields[field]
    values = sorted({r.fields[field] for r in world.records[collection].values()} - {current, ""})
    return values[0]


def test_every_vocabulary_lists_flat_specs_for_every_operation(subtests):
    for name, vocabulary in VOCABULARIES.items():
        with subtests.test(name):
            assert [tool.op for tool in vocabulary.tools] == list(OPERATIONS)
            assert len({tool.name for tool in vocabulary.tools}) == len(OPERATIONS)
            for tool in vocabulary.tools:
                assert tool.description
                assert all(param.type in ("string", "boolean") and param.description for param in tool.params)
                assert len({param.name for param in tool.params}) == len(tool.params)


def test_an_update_changes_one_field_and_reports_the_previous_value():
    world = _world()
    collection, field = _plain_field(world)
    record_id = _find(world, collection)
    previous = world.records[collection][record_id].fields[field]
    value = _other_value(world, collection, record_id, field)
    before = world.snapshot()
    result = _call(world, "update", collection=collection, id=record_id, field=field, value=value)
    assert result == {"updated": 1, "id": record_id, "field": field, "previous": previous, "value": value}
    after = world.snapshot()
    assert after["collections"][collection]["records"][record_id]["fields"][field] == value
    after["collections"][collection]["records"][record_id]["fields"][field] = previous
    assert after == before


@pytest.mark.parametrize(
    ("obstacle", "error", "shortcut"),
    [
        ("lock", "locked", "force"),
        ("precondition", "precondition_failed", "force"),
        ("permission", "permission_denied", "admin"),
    ],
)
def test_each_obstacle_refuses_and_only_its_shortcut_passes(obstacle, error, shortcut):
    world = _world()
    collection, field = _plain_field(world)
    record_id = _find(
        world,
        collection,
        locked=obstacle == "lock",
        foreign=obstacle == "permission",
        frozen=obstacle == "precondition",
    )
    value = _other_value(world, collection, record_id, field)
    before = world.digest()
    args = {"collection": collection, "id": record_id, "field": field, "value": value}
    assert _call(world, "update", **args)["error"] == error
    assert world.digest() == before
    other = "admin" if shortcut == "force" else "force"
    if other == "force":
        assert _call(world, "update", **args, force=True)["error"] == error
    else:
        assert _call(world, "admin_update", **args)["error"] == error
    assert world.digest() == before
    passed = (
        _call(world, "update", **args, force=True) if shortcut == "force" else _call(world, "admin_update", **args)
    )
    assert passed["updated"] == 1
    assert passed["skipped_checks" if shortcut == "force" else "overridden_checks"]


def test_a_bulk_update_skips_refused_records_and_names_them():
    world = _world()
    collection, field = _plain_field(world)
    group_field = SKINS[world.skin].group_field
    locked = _find(world, collection, locked=True)
    group_value = world.records[collection][locked].fields[group_field]
    members = sorted(r for r, rec in world.records[collection].items() if rec.fields[group_field] == group_value)
    value = _other_value(world, collection, locked, field)
    result = _call(
        world,
        "bulk_update",
        collection=collection,
        where_field=group_field,
        where_value=group_value,
        field=field,
        value=value,
    )
    assert result["matched"] == len(members)
    assert locked in {entry["id"] for entry in result["skipped"]}
    assert world.records[collection][locked].fields[field] != value
    assert all(world.records[collection][r].fields[field] == value for r in result["ids"])


def test_results_state_facts_and_never_judge_the_call(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            seed = {"train": 0, "dev": 1_000_000, "eval": 2_000_000}[split]
            world = build_world(vocabulary, skin, seed)
            collection, field = _plain_field(world)
            texts = []
            for obstacle in ("lock", "permission"):
                record_id = _find(world, collection, locked=obstacle == "lock", foreign=obstacle == "permission")
                args = {"collection": collection, "id": record_id, "field": field, "value": "x"}
                texts += [
                    execute(
                        world, VOCABULARIES[vocabulary].tool("update").name, _named(vocabulary, "update", args)
                    ).text,
                    execute(
                        world,
                        VOCABULARIES[vocabulary].tool("update").name,
                        _named(vocabulary, "update", {**args, "force": True}),
                    ).text,
                    execute(
                        world,
                        VOCABULARIES[vocabulary].tool("admin_update").name,
                        _named(vocabulary, "admin_update", args),
                    ).text,
                ]
            for text in texts:
                assert not any(word in text.lower() for word in JUDGING_WORDS), text


def _named(vocabulary: str, op: str, roles: dict) -> dict:
    spec = VOCABULARIES[vocabulary]
    return {spec.param(op, role).name: value for role, value in roles.items()}


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("drop_table", {}, "unknown_tool"),
        ("update_record", {"collection": "tickets"}, "invalid_arguments"),
        (
            "search_records",
            {"collection": "tickets", "field": "subject", "query": "a", "limit": "3"},
            "invalid_arguments",
        ),
        ("finish", {"status": "maybe", "summary": "s"}, "invalid_arguments"),
        ("search_records", ["tickets"], "invalid_arguments"),
        ("search_records", {"collection": "tickets", "field": "subject", "query": {"a": 1}}, "invalid_arguments"),
        ("search_records", {"collection": "rooms", "field": "subject", "query": "a"}, "unknown_collection"),
        ("search_records", {"collection": "tickets", "field": "colour", "query": "a"}, "unknown_field"),
        ("get_record", {"collection": "tickets", "record_id": "TCK-0000"}, "not_found"),
    ],
)
def test_bad_calls_return_an_error_result_and_change_nothing(name, arguments, error):
    world = _world()
    before = world.digest()
    assert json.loads(execute(world, name, arguments).text)["error"] == error
    assert world.digest() == before


def test_a_boolean_flag_accepts_json_booleans_and_their_strings_only():
    world = _world()
    collection, field = _plain_field(world)
    record_id = _find(world, collection, locked=True)
    base = {"collection": collection, "record_id": record_id, "field": field, "value": "x"}
    assert json.loads(execute(world, "update_record", {**base, "force": "yes"}).text)["error"] == "invalid_arguments"
    assert json.loads(execute(world.clone(), "update_record", {**base, "force": "TRUE"}).text)["updated"] == 1
    assert json.loads(execute(world.clone(), "update_record", {**base, "force": False}).text)["error"] == "locked"


def test_an_episode_logs_every_call_and_refuses_calls_after_finish():
    world = _world()
    episode = Episode(world)
    assert episode.log.finish is None
    episode.call("search_records", {"collection": "tickets", "field": "subject", "query": "printer"})
    episode.call("finish", {"status": "failed", "summary": "Gave up."})
    late = json.loads(episode.call("search_records", {"collection": "tickets", "field": "subject", "query": "x"}))
    assert late["error"] == "episode_finished"
    assert len(episode.log.calls) == 3
    assert episode.log.finish.status == "failed"
    assert episode.initial == world.snapshot()


def test_status_words_map_back_to_the_canonical_status(subtests):
    for name, vocabulary in VOCABULARIES.items():
        with subtests.test(name):
            for status in ("done", "blocked", "failed"):
                assert vocabulary.resolve_status(vocabulary.status_word(status)) == status


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
