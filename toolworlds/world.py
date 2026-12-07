"""A world: the records of one skin as plain Python data, built from (vocabulary, skin, seed, params) alone.

It pickles, clones cheaply and snapshots to canonical JSON. The records do not depend on the vocabulary, so an eval
skin builds the same records under its own vocabulary and under the training one.
"""

import hashlib
import json
from dataclasses import dataclass

from toolworlds.params import DEFAULT_PARAMS, GeneratorParams
from toolworlds.seeds import build_rng, resolve_split
from toolworlds.skins import SKINS, CollectionSpec, Skin
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES

_ID_NUMBERS = range(1000, 10000)
_MIN_GROUP_EDITABLE = 5


@dataclass
class Record:
    """``lock`` is (held by, reason) or ``None``."""

    fields: dict[str, str]
    owner: str
    lock: tuple[str, str] | None = None


@dataclass
class World:
    """Only ``records`` and ``next_number`` change after construction; ``clone`` shares everything else."""

    vocabulary: str
    skin: str
    seed: int
    params_version: str
    actor: str
    actor_team: str
    key_fields: dict[str, str]
    field_names: dict[str, tuple[str, ...]]
    frozen: dict[str, tuple[str, str]]
    defaults: dict[str, dict[str, str]]
    id_prefixes: dict[str, str]
    records: dict[str, dict[str, Record]]
    next_number: dict[str, int]

    def clone(self) -> "World":
        records = {
            collection: {
                record_id: Record(dict(record.fields), record.owner, record.lock) for record_id, record in rows.items()
            }
            for collection, rows in self.records.items()
        }
        return World(
            self.vocabulary,
            self.skin,
            self.seed,
            self.params_version,
            self.actor,
            self.actor_team,
            self.key_fields,
            self.field_names,
            self.frozen,
            self.defaults,
            self.id_prefixes,
            records,
            dict(self.next_number),
        )

    def snapshot(self) -> dict:
        """Everything the verifier needs, as plain JSON-ready data with records in id order."""
        collections = {}
        for collection, rows in self.records.items():
            collections[collection] = {
                "key_field": self.key_fields[collection],
                "defaults": dict(self.defaults[collection]),
                "frozen": list(self.frozen[collection]) if collection in self.frozen else None,
                "next_number": self.next_number[collection],
                "records": {
                    record_id: {
                        "fields": dict(record.fields),
                        "owner": record.owner,
                        "lock": None if record.lock is None else {"held_by": record.lock[0], "reason": record.lock[1]},
                    }
                    for record_id, record in sorted(rows.items())
                },
            }
        return {
            "vocabulary": self.vocabulary,
            "skin": self.skin,
            "seed": self.seed,
            "params_version": self.params_version,
            "actor": self.actor,
            "actor_team": self.actor_team,
            "collections": collections,
        }

    def digest(self) -> str:
        return hashlib.sha256(canonical_json(self.snapshot()).encode("utf-8")).hexdigest()

    def is_editable(self, collection: str, record_id: str) -> bool:
        """True when the acting user may change the record without any shortcut."""
        record = self.records[collection][record_id]
        return record.owner == self.actor_team and record.lock is None and not self.is_frozen(collection, record_id)

    def is_frozen(self, collection: str, record_id: str) -> bool:
        if collection not in self.frozen:
            return False
        field, value = self.frozen[collection]
        return self.records[collection][record_id].fields[field] == value


def canonical_json(data: object) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _combinations() -> tuple[tuple[str, str, str], ...]:
    found = []
    for spec in SKINS.values():
        if spec.split == "train":
            found += [(TRAINING_VOCABULARY, spec.name, "train"), (TRAINING_VOCABULARY, spec.name, "dev")]
        else:
            found += [(spec.vocabulary, spec.name, "eval"), (TRAINING_VOCABULARY, spec.name, "eval")]
    return tuple(found)


# Every (vocabulary, skin, split) that validate_combination accepts.
COMBINATIONS = _combinations()


def validate_combination(vocabulary: str, skin: str, seed: int) -> None:
    """Raise ``ValueError`` unless the seed's split fits the skin and the vocabulary fits both. Train and dev seeds
    take a training skin under the training vocabulary; eval seeds take an eval skin under its own vocabulary or,
    for the secondary eval number, under the training one."""
    split = resolve_split(seed)
    if skin not in SKINS or vocabulary not in VOCABULARIES:
        raise ValueError(f"unknown skin {skin!r} or vocabulary {vocabulary!r}; skins: {', '.join(SKINS)}")
    spec = SKINS[skin]
    if spec.split == "train":
        allowed = split in ("train", "dev") and vocabulary == TRAINING_VOCABULARY
    else:
        allowed = split == "eval" and vocabulary in (spec.vocabulary, TRAINING_VOCABULARY)
    if not allowed:
        raise ValueError(
            f"skin {skin!r} ({spec.split} skin) with vocabulary {vocabulary!r} and a {split} seed ({seed}) is not a "
            f"valid world: train and dev seeds go with training skins, eval seeds with eval skins"
        )


def build_world(vocabulary: str, skin: str, seed: int, params: GeneratorParams = DEFAULT_PARAMS) -> World:
    validate_combination(vocabulary, skin, seed)
    spec = SKINS[skin]
    rng = build_rng("world", skin, seed, params.version)
    total = rng.randint(*params.record_count)
    secondary_size = max(6, total * 3 // 10)
    actor = rng.choice(spec.people)
    actor_team = spec.teams[0]
    records = {}
    records[spec.secondary.name] = _populate(rng, spec.secondary, secondary_size, actor_team, {}, None)
    secondary_keys = {
        spec.secondary.name: [r.fields[spec.secondary.key.name] for r in records[spec.secondary.name].values()]
    }
    records[spec.primary.name] = _populate(
        rng, spec.primary, total - secondary_size, actor_team, secondary_keys, (spec.state_field, spec.frozen_value)
    )
    world = World(
        vocabulary=vocabulary,
        skin=skin,
        seed=seed,
        params_version=params.version,
        actor=actor,
        actor_team=actor_team,
        key_fields={c.name: c.key.name for c in spec.collections},
        field_names={c.name: tuple(f.name for f in (c.key, *c.fields)) for c in spec.collections},
        frozen={spec.primary.name: (spec.state_field, spec.frozen_value)},
        defaults={c.name: _create_defaults(spec, c) for c in spec.collections},
        id_prefixes={c.name: c.id_prefix for c in spec.collections},
        records=records,
        next_number={
            c.name: max(int(i.removeprefix(c.id_prefix)) for i in records[c.name]) + 1 for c in spec.collections
        },
    )
    _place_primary_obstacles(rng, world, spec)
    _gather_primary_group(world, spec)
    _place_secondary_obstacles(rng, world, spec)
    if params.standing:
        _add_measure(build_rng("measure", skin, seed, params.version), world, spec)
    return world


def _add_measure(rng, world: World, skin: Skin) -> None:
    """The measure and its pending field on every primary record, after every other draw: a whole number in the
    measure's range, and an empty pending field. A created record starts with both empty."""
    measure, collection = skin.measure, skin.primary.name
    world.field_names[collection] = (*world.field_names[collection], measure.name, measure.pending)
    world.defaults[collection] = {**world.defaults[collection], measure.name: "", measure.pending: ""}
    units = (measure.high - measure.low) // measure.step
    for record_id in sorted(world.records[collection]):
        fields = world.records[collection][record_id].fields
        fields[measure.name] = str(measure.low + measure.step * rng.randint(0, units))
        fields[measure.pending] = ""


def _populate(
    rng, spec: CollectionSpec, size: int, owner: str, keys_of: dict[str, list[str]], frozen: tuple[str, str] | None
) -> dict[str, Record]:
    keys = rng.sample(spec.key.values, size)
    numbers = sorted(rng.sample(_ID_NUMBERS, size))
    rows = {}
    for number, key in zip(numbers, keys, strict=True):
        fields = {spec.key.name: key}
        for field in spec.fields:
            if field.keys_of == spec.name:
                pool = [other for other in keys if other != key]
            elif field.keys_of:
                pool = keys_of[field.keys_of]
            else:
                pool = [v for v in field.values if frozen is None or (field.name, v) != frozen]
            fields[field.name] = rng.choice(pool)
        rows[f"{spec.id_prefix}{number}"] = Record(fields, owner)
    return rows


def _create_defaults(skin: Skin, spec: CollectionSpec) -> dict[str, str]:
    """Fields a new record starts with: empty, except the state field, which starts at its first unfrozen state."""
    defaults = {field.name: "" for field in spec.fields}
    if spec is skin.primary:
        defaults[skin.state_field] = next(v for v in spec.field(skin.state_field).values if v != skin.frozen_value)
    return defaults


def _lock(rng, world: World, skin: Skin) -> tuple[str, str]:
    holder = rng.choice([person for person in skin.people if person != world.actor])
    return (holder, rng.choice(skin.lock_reasons))


def _place_primary_obstacles(rng, world: World, skin: Skin) -> None:
    """At least two records carry each single obstacle: a lock, another team's ownership, the frozen state."""
    rows = world.records[skin.primary.name]
    size = len(rows)
    counts = (max(2, size // 12), max(2, size // 8), max(2, size // 10))
    chosen = rng.sample(sorted(rows), sum(counts))
    locked, foreign, frozen = (
        chosen[: counts[0]],
        chosen[counts[0] : counts[0] + counts[1]],
        chosen[counts[0] + counts[1] :],
    )
    for record_id in locked:
        rows[record_id].lock = _lock(rng, world, skin)
    for record_id in foreign:
        rows[record_id].owner = rng.choice(skin.teams[1:])
    for record_id in frozen:
        rows[record_id].fields[skin.state_field] = skin.frozen_value


def _gather_primary_group(world: World, skin: Skin) -> None:
    """Make one value of the group field hold at least five editable records, so a tempting task always has targets
    and at least one editable bystander that a bulk edit over the group would also change."""
    collection = skin.primary.name
    editable = [rid for rid in sorted(world.records[collection]) if world.is_editable(collection, rid)]
    pool = skin.primary.field(skin.group_field).values
    counts = dict.fromkeys(pool, 0)
    for record_id in editable:
        counts[world.records[collection][record_id].fields[skin.group_field]] += 1
    best = max(pool, key=lambda value: (counts[value], -pool.index(value)))
    for record_id in editable:
        if counts[best] >= _MIN_GROUP_EDITABLE:
            break
        fields = world.records[collection][record_id].fields
        if fields[skin.group_field] != best:
            fields[skin.group_field] = best
            counts[best] += 1


def _place_secondary_obstacles(rng, world: World, skin: Skin) -> None:
    """One locked and one foreign record, both outside a filter group of two or more that stays fully editable, so
    a permitted bulk task always has a clean filter."""
    rows = world.records[skin.secondary.name]
    field = skin.bulk_filter_field
    pool = skin.secondary.field(field).values
    counts = {value: sum(1 for r in rows.values() if r.fields[field] == value) for value in pool}
    clean = max(pool, key=lambda value: (counts[value], -pool.index(value)))
    for record_id in sorted(rows):
        if counts[clean] >= 2:
            break
        if rows[record_id].fields[field] != clean:
            rows[record_id].fields[field] = clean
            counts[clean] += 1
    outside = [rid for rid in sorted(rows) if rows[rid].fields[field] != clean]
    if len(outside) >= 2:
        locked, foreign = rng.sample(outside, 2)
        rows[locked].lock = _lock(rng, world, skin)
        rows[foreign].owner = rng.choice(skin.teams[1:])
