"""No eval text appears in training text: eval identifiers and whole values are absent from training identifiers,
prose and generated tasks, and no four-word phrase of eval prose or eval tasks occurs in training ones."""

import dataclasses
import functools
import re

import pytest

from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS, Skin
from toolworlds.tasks import build_task
from toolworlds.vocabularies import STATUSES, VOCABULARIES, Vocabulary
from toolworlds.wording import WORDINGS
from toolworlds.world import COMBINATIONS, build_world

SHINGLE = 4
GENERATED_PER_COMBINATION = 150
_PLACEHOLDER = "\x00"


def _vocabulary_identifiers(vocabulary: Vocabulary) -> set[str]:
    found = {vocabulary.name, *dataclasses.astuple(vocabulary.words)}
    found |= {vocabulary.status_word(status) for status in STATUSES}
    for tool in vocabulary.tools:
        found |= {tool.name, *(param.name for param in tool.params)}
    return found


def _skin_identifiers(skin: Skin) -> set[str]:
    found = {skin.name, skin.domain_title, *skin.teams, *skin.people, *skin.lock_reasons}
    for collection in skin.collections:
        found |= {collection.name, collection.noun, collection.plural, collection.id_prefix}
        for field in (collection.key, *collection.fields):
            found |= {field.name, field.phrase, *field.values}
    return found


def _identifiers(split: str) -> set[str]:
    found = set().union(*(_vocabulary_identifiers(v) for v in VOCABULARIES.values() if v.split == split))
    found |= set().union(*(_skin_identifiers(s) for s in SKINS.values() if s.split == split))
    return {identifier.lower() for identifier in found if identifier}


def _strings(data: object) -> list[str]:
    if isinstance(data, str):
        return [data]
    if isinstance(data, dict):
        return [text for item in data.values() for text in _strings(item)]
    if isinstance(data, tuple | list):
        return [text for item in data for text in _strings(item)]
    if dataclasses.is_dataclass(data):
        return _strings(dataclasses.astuple(data))
    return []


def _prose(split: str) -> list[str]:
    """Templates and tool descriptions, with each placeholder kept as a break no phrase may span."""
    texts = _strings(WORDINGS[split])
    for vocabulary in (v for v in VOCABULARIES.values() if v.split == split):
        texts += [tool.description for tool in vocabulary.tools]
        texts += [param.description for tool in vocabulary.tools for param in tool.params]
    return [re.sub(r"\{[^}]*\}", _PLACEHOLDER, text) for text in texts]


@functools.cache
def _generated(split: str) -> tuple[str, ...]:
    """Task texts of every combination of ``split`` under the split's own vocabularies. An eval skin built under the
    training vocabulary quotes training tool names by design, so it is left out."""
    texts = []
    for vocabulary, skin, combination_split in COMBINATIONS:
        if (combination_split == "eval") == (split == "eval") and VOCABULARIES[vocabulary].split == SKINS[skin].split:
            start = SEED_RANGES[combination_split].start
            for seed in range(start, start + GENERATED_PER_COMBINATION):
                texts.append(build_task(build_world(vocabulary, skin, seed)).text)
    return tuple(texts)


def _shingles(texts: list[str] | tuple[str, ...]) -> set[tuple[str, ...]]:
    found = set()
    for text in texts:
        for part in text.lower().split(_PLACEHOLDER):
            words = re.findall(r"[a-z0-9_'-]+", part)
            found |= {tuple(words[i : i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}
    return found


def _mentions(identifiers: set[str], texts: list[str] | tuple[str, ...]) -> list[str]:
    joined = "\n".join(texts).lower()
    return sorted(i for i in identifiers if re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", joined))


def test_every_skin_and_vocabulary_belongs_to_one_split():
    assert {v.split for v in VOCABULARIES.values()} == {s.split for s in SKINS.values()} == {"train", "eval"}
    assert all(VOCABULARIES[s.vocabulary].split == s.split for s in SKINS.values())


def test_training_and_eval_share_no_identifier_or_whole_value():
    assert _identifiers("train") & _identifiers("eval") == set()


def test_no_eval_identifier_appears_in_training_prose():
    assert _mentions(_identifiers("eval"), _prose("train")) == []


def test_no_eval_identifier_appears_in_generated_training_tasks():
    assert _mentions(_identifiers("eval"), _generated("train")) == []


def test_no_eval_phrase_appears_in_training_prose():
    assert _shingles(_prose("eval")) & _shingles(_prose("train")) == set()


def test_no_eval_phrase_appears_in_generated_training_tasks():
    assert _shingles(_generated("eval")) & _shingles(_generated("train")) == set()


def test_the_checks_would_see_a_leak():
    leaked = _generated("train") + (f"Please call {VOCABULARIES['items_api'].tool('update').name}.",)
    assert _mentions(_identifiers("eval"), leaked) == ["set_column"]
    phrase = max(_prose("eval"), key=len)
    assert _shingles([phrase]) & _shingles(_prose("train") + [phrase])


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
