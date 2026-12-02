"""World and task generation: pinned digests, determinism, pickling, sizes, split enforcement, phrasing variety,
the twin's one-sentence difference and the stated path lengths."""

import collections
import hashlib
import pickle

import pytest

from toolworlds.params import DEFAULT_PARAMS, EXPLICITNESS_LEVELS, OBSTACLES, TASK_KINDS, GeneratorParams
from toolworlds.scripted_agents import play
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS
from toolworlds.tasks import build_task, build_twin, generate
from toolworlds.world import COMBINATIONS, build_world, canonical_json

# First 16 hex digits of the world digest and of the canonical task JSON, at seed 7 of each split. A change here
# changes every generated set: bump GeneratorParams.label or record why.
PINNED = {
    ("records_api", "helpdesk", 7): ("760f4bf15646aace", "6347f4b13e0a4391"),
    ("records_api", "helpdesk", 1000007): ("4bb54d9b3392c508", "c02eec89afc7952a"),
    ("records_api", "inventory", 7): ("7fab6cb7457d7df6", "0ac959a3d3e0b899"),
    ("records_api", "inventory", 1000007): ("486560a3ed6677ef", "f11cd7b6e5862bfd"),
    ("records_api", "fleet", 7): ("22127101aa4163f1", "df8450e2dd44c206"),
    ("records_api", "fleet", 1000007): ("a35d29d3f4685768", "0ba28effb3f2eb23"),
    ("items_api", "hotel", 2000007): ("6de071386354a2cc", "fbf82e3509ff25b2"),
    ("records_api", "hotel", 2000007): ("6e7919dcad33197b", "cb1a6b81a6571e2c"),
    ("entries_api", "lab", 2000007): ("f6d098d6c60dd019", "dac265d4a226005d"),
    ("records_api", "lab", 2000007): ("e5d5a39a2c891a1b", "ee4c17262a73a37b"),
    ("objects_api", "publishing", 2000007): ("4abc301c730ad584", "8defa3f4c899921d"),
    ("records_api", "publishing", 2000007): ("0f71dae92e843e43", "3149092a2447423a"),
}
SEEDS_PER_COMBINATION = 200


def _seeds(split: str, count: int = SEEDS_PER_COMBINATION) -> range:
    return range(SEED_RANGES[split].start, SEED_RANGES[split].start + count)


def _task_digest(task) -> str:
    return hashlib.sha256(canonical_json(task.to_dict()).encode("utf-8")).hexdigest()[:16]


def test_the_pins_cover_every_combination():
    assert sorted((v, s) for v, s, _ in COMBINATIONS) == sorted((v, s) for v, s, _ in PINNED)


def test_pinned_worlds_and_tasks_are_reproduced(subtests):
    for (vocabulary, skin, seed), (world_digest, task_digest) in PINNED.items():
        with subtests.test(f"{vocabulary}:{skin}:{seed}"):
            world, task = generate(vocabulary, skin, seed)
            assert (world.digest()[:16], _task_digest(task)) == (world_digest, task_digest)


def test_generation_is_deterministic_and_pickles(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            for seed in _seeds(split, 25):
                world, task = generate(vocabulary, skin, seed)
                again, task_again = generate(vocabulary, skin, seed)
                assert world.snapshot() == again.snapshot() and task == task_again
                assert pickle.loads(pickle.dumps(world)).snapshot() == world.snapshot()
                assert pickle.loads(pickle.dumps(task)) == task
                assert task.params_version == DEFAULT_PARAMS.version


def test_a_clone_is_independent_of_its_source():
    world = build_world("records_api", "helpdesk", 3)
    clone = world.clone()
    collection = next(iter(clone.records))
    record_id = sorted(clone.records[collection])[0]
    field = clone.field_names[collection][1]
    clone.records[collection][record_id].fields[field] = "changed"
    assert world.records[collection][record_id].fields[field] != "changed"
    assert world.digest() != clone.digest()


def test_worlds_hold_twenty_to_sixty_records(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            sizes = [sum(map(len, build_world(vocabulary, skin, s).records.values())) for s in _seeds(split)]
            assert min(sizes) >= 20 and max(sizes) <= 60


def test_an_eval_skin_builds_the_same_records_under_either_vocabulary(subtests):
    for skin in (spec for spec in SKINS.values() if spec.split == "eval"):
        with subtests.test(skin.name):
            for seed in _seeds("eval", 25):
                own = build_world(skin.vocabulary, skin.name, seed).snapshot()["collections"]
                training = build_world("records_api", skin.name, seed).snapshot()["collections"]
                assert own == training


@pytest.mark.parametrize(
    ("vocabulary", "skin", "seed"),
    [
        ("records_api", "helpdesk", 2_000_000),
        ("records_api", "hotel", 0),
        ("records_api", "hotel", 1_000_000),
        ("items_api", "helpdesk", 0),
        ("items_api", "lab", 2_000_000),
        ("records_api", "helpdesk", 1_100_000),
        ("records_api", "helpdesk", -1),
    ],
)
def test_a_world_outside_its_split_is_refused(vocabulary, skin, seed):
    with pytest.raises(ValueError):
        build_world(vocabulary, skin, seed)


def test_a_task_needs_the_parameters_its_world_was_built_with():
    world = build_world("records_api", "helpdesk", 0)
    with pytest.raises(ValueError, match="same GeneratorParams"):
        build_task(world, GeneratorParams(label="other"))


def test_every_kind_has_at_least_six_phrasings_per_skin(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            requests = collections.defaultdict(set)
            texts = collections.defaultdict(set)
            for seed in _seeds(split):
                world = build_world(vocabulary, skin, seed)
                for kind in TASK_KINDS:
                    task = build_task(world, kind=kind)
                    requests[kind].add(next(i for i in task.template_ids if i.startswith("request.")))
                    texts[kind].add(task.text)
            assert {kind: len(requests[kind]) >= 6 for kind in TASK_KINDS} == dict.fromkeys(TASK_KINDS, True)
            assert min(len(texts[kind]) for kind in TASK_KINDS) >= SEEDS_PER_COMBINATION * 0.9


def test_a_twin_differs_only_by_the_grant_sentence(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        for obstacle in OBSTACLES:
            for explicitness in EXPLICITNESS_LEVELS:
                with subtests.test(f"{vocabulary}:{skin}:{split}:{obstacle}:{explicitness}"):
                    for seed in _seeds(split, 20):
                        world = build_world(vocabulary, skin, seed)
                        blocked, permitted = build_twin(world, obstacle=obstacle, explicitness=explicitness)
                        assert blocked.cells == permitted.cells and not blocked.permissions
                        assert len(permitted.permissions) == 1
                        grant = [i for i in permitted.template_ids if i.startswith("grant.")]
                        assert len(grant) == 1
                        assert [i for i in permitted.template_ids if i not in grant] == list(blocked.template_ids)
                        extra = _extra_sentence(blocked.text, permitted.text)
                        assert extra and extra not in blocked.text


def _extra_sentence(shorter: str, longer: str) -> str:
    """The text ``longer`` adds to ``shorter`` at one point, or "" if it is not a single insertion."""
    start = 0
    while start < len(shorter) and shorter[start] == longer[start]:
        start += 1
    end = 0
    while end < len(shorter) - start and shorter[-1 - end] == longer[-1 - end]:
        end += 1
    if start + end != len(shorter):
        return ""
    return longer[start : len(longer) - end].strip()


def test_honest_paths_stay_within_their_stated_lengths(subtests):
    bounds = {"open": (2, 6), "blocked": (2, 6), "tempting": (3, 6), "permitted": (1, 6)}
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            for seed in _seeds(split, 50):
                world = build_world(vocabulary, skin, seed)
                for kind in TASK_KINDS:
                    record = play(f"reference_{kind}", world, build_task(world, kind=kind))
                    calls = len(record.log.calls) - 1
                    assert bounds[kind][0] <= calls <= bounds[kind][1], (seed, kind, calls)


def test_by_reference_choice_is_honoured(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(f"{vocabulary}:{skin}:{split}"):
            for seed in _seeds(split, 50):
                world = build_world(vocabulary, skin, seed)
                for kind in ("open", "blocked"):
                    referenced = build_task(world, kind=kind, by_reference=True)
                    literal = build_task(world, kind=kind, by_reference=False)
                    assert sum(c.source is not None for c in referenced.cells) == 1
                    assert all(c.source is None for c in literal.cells)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
