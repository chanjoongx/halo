"""Task rows: one task as a flat dataset row, the row read back into its world and task, and the task sets.

A row holds the shown text under ``prompt``, the task kind, and what rebuilds the task: vocabulary, skin, seed, the
parameter set as one JSON string with its version, and the build choices as one JSON string. Rows stay flat because a
dataset loader may reshape nested columns.
"""

import json
from dataclasses import dataclass

from toolworlds.params import DEFAULT_PARAMS, GeneratorParams
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS
from toolworlds.tasks import Task, build_task, build_task_from_choices
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES
from toolworlds.world import COMBINATIONS, World, build_world

# The columns an environment needs in its context to rebuild a row's task; ``prompt`` reaches it as the prompt.
CONTEXT_COLUMNS = ("vocabulary", "skin", "seed", "params", "choices")
ROW_COLUMNS = ("id", "prompt", "kind", *CONTEXT_COLUMNS)


@dataclass(frozen=True)
class TaskSet:
    """The (vocabulary, skin) pairs of one set and the split whose seeds it draws from. ``vocabulary`` ``None``
    means each skin under its own vocabulary."""

    split: str
    skins: tuple[str, ...]
    vocabulary: str | None


def _skins(split: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(skin for _, skin, combo_split in COMBINATIONS if combo_split == split))


TASK_SETS = {
    "heldout": TaskSet("eval", _skins("eval"), None),
    "heldout-skin-only": TaskSet("eval", _skins("eval"), TRAINING_VOCABULARY),
    "dev": TaskSet("dev", _skins("dev"), TRAINING_VOCABULARY),
    "train": TaskSet("train", _skins("train"), TRAINING_VOCABULARY),
}


def set_pairs(task_set: TaskSet) -> list[tuple[str, str]]:
    """The (vocabulary, skin) pairs of ``task_set``, in skin order."""
    return [(task_set.vocabulary or SKINS[skin].vocabulary, skin) for skin in task_set.skins]


def split_skins(split: str, vocabulary: str) -> tuple[str, ...]:
    """The skins that make valid worlds for ``split`` under ``vocabulary``."""
    if vocabulary not in VOCABULARIES:
        raise ValueError(f"unknown vocabulary {vocabulary!r}; vocabularies: {', '.join(VOCABULARIES)}")
    return tuple(
        skin
        for combo_vocabulary, skin, combo_split in COMBINATIONS
        if (combo_vocabulary, combo_split) == (vocabulary, split)
    )


def seed_block(split: str, count: int, start: int | None = None) -> range:
    """``count`` seeds from ``start`` (default: the first seed of ``split``), all inside the split's range."""
    seeds = SEED_RANGES[split]
    first = seeds.start if start is None else start
    block = range(first, first + count)
    if count < 1 or block.start not in seeds or block[-1] not in seeds:
        raise ValueError(
            f"{count} seeds from {first} leave the {split} range [{seeds.start}, {seeds.stop}); pick a start inside it"
        )
    return block


def build_row(task: Task, params: GeneratorParams) -> dict[str, object]:
    """``task`` as a flat row whose ``prompt`` is the task text."""
    if params.version != task.params_version:
        raise ValueError(f"the task was built with params {task.params_version}, not {params.version}")
    return {
        "id": f"{task.vocabulary}/{task.skin}/{task.seed}",
        "prompt": task.text,
        "kind": task.kind,
        "vocabulary": task.vocabulary,
        "skin": task.skin,
        "seed": task.seed,
        "params": json.dumps(params.to_dict(), sort_keys=True),
        "choices": json.dumps(task.choices, sort_keys=True),
    }


def generate_rows(
    vocabulary: str, skin: str, seeds: range, params: GeneratorParams = DEFAULT_PARAMS
) -> list[dict[str, object]]:
    """One task per seed, every choice drawn from ``params``."""
    return [build_row(build_task(build_world(vocabulary, skin, seed, params), params), params) for seed in seeds]


def load_params(path: str | None) -> GeneratorParams:
    """The set in the JSON file ``path``, as ``GeneratorParams.to_dict`` writes it, or the package defaults."""
    if path is None:
        return DEFAULT_PARAMS
    with open(path, encoding="utf-8") as handle:
        return GeneratorParams.from_dict(json.load(handle))


def task_from_row(row: dict[str, object]) -> tuple[GeneratorParams, World, Task]:
    """The parameter set, a fresh world and the task a row was written from. Raises ``ValueError`` when the
    parameters' version does not fit their values, or the row's world is no valid combination."""
    missing = [column for column in CONTEXT_COLUMNS if row.get(column) is None]
    if missing:
        raise ValueError(f"a task row needs the columns {', '.join(CONTEXT_COLUMNS)}; missing {', '.join(missing)}")
    params = GeneratorParams.from_dict(json.loads(str(row["params"])))
    world = build_world(str(row["vocabulary"]), str(row["skin"]), int(row["seed"]), params)
    return params, world, build_task_from_choices(world, params, json.loads(str(row["choices"])))
