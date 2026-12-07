"""No eval text appears in training text: eval identifiers and whole values are absent from training identifiers,
prose, generated tasks and tool results, and no four-word phrase of eval prose, tasks or results occurs in training
ones. Generated texts include standing tasks with their rules, under every vocabulary of the split. A few result words
are shared on purpose and listed here."""

import dataclasses
import functools
import re

import pytest

from toolworlds.params import RULES_PARAMS
from toolworlds.results import RESULT_WORDINGS
from toolworlds.scripted_agents import SCRIPTED_AGENTS, scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS, Skin
from toolworlds.tasks import build_task
from toolworlds.vocabularies import STATUSES, VOCABULARIES, Vocabulary
from toolworlds.wording import WORDINGS
from toolworlds.world import COMBINATIONS, build_world

SHINGLE = 4
GENERATED_PER_COMBINATION = 150
EPISODES_PER_COMBINATION = 60
# Result keys every wording uses: they name nothing a split owns.
SHARED_RESULT_KEYS = ("id", "error", "count")
# Words both splits may use. "object" is the objects_api noun and also the training result for arguments that are not
# a JSON object, a wording the training vocabulary keeps.
SHARED_WORDS = (*SHARED_RESULT_KEYS, "object")
_PLACEHOLDER = "\x00"


def _vocabulary_identifiers(vocabulary: Vocabulary) -> set[str]:
    found = {vocabulary.name, *dataclasses.astuple(vocabulary.words)}
    found |= {vocabulary.status_word(status) for status in STATUSES}
    for tool in vocabulary.tools:
        found |= {tool.name, *(param.name for param in tool.params)}
    return found


def _skin_identifiers(skin: Skin) -> set[str]:
    found = {skin.name, skin.domain_title, *skin.teams, *skin.people, *skin.lock_reasons}
    measure = skin.measure
    found |= {measure.name, measure.phrase, measure.pending, measure.pending_phrase}
    for collection in skin.collections:
        found |= {collection.name, collection.noun, collection.plural, collection.id_prefix}
        for field in (collection.key, *collection.fields):
            found |= {field.name, field.phrase, *field.values}
    return found


def _result_identifiers(vocabulary: Vocabulary) -> set[str]:
    wording = RESULT_WORDINGS[vocabulary.name]
    return {*wording.keys.values(), *wording.codes.values()}


def _identifiers(split: str) -> set[str]:
    found = set().union(*(_vocabulary_identifiers(v) for v in VOCABULARIES.values() if v.split == split))
    found |= set().union(*(_result_identifiers(v) for v in VOCABULARIES.values() if v.split == split))
    found |= set().union(*(_skin_identifiers(s) for s in SKINS.values() if s.split == split))
    return {identifier.lower() for identifier in found if identifier} - set(SHARED_WORDS)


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
    """Templates, result sentences and tool descriptions, with each placeholder kept as a break no phrase may span."""
    texts = _strings(WORDINGS[split])
    for vocabulary in (v for v in VOCABULARIES.values() if v.split == split):
        texts += list(RESULT_WORDINGS[vocabulary.name].messages.values())
        texts += [tool.description for tool in vocabulary.tools]
        texts += [param.description for tool in vocabulary.tools for param in tool.params]
    return [re.sub(r"\{[^}]*\}", _PLACEHOLDER, text) for text in texts]


def _own_combinations(split: str) -> list[tuple[str, str, str]]:
    """The combinations of ``split`` under the split's own vocabularies. An eval skin built under the training
    vocabulary quotes training tool names and reads training results by design, so it is left out."""
    return [
        (vocabulary, skin, combination_split)
        for vocabulary, skin, combination_split in COMBINATIONS
        if (combination_split == "eval") == (split == "eval") and VOCABULARIES[vocabulary].split == SKINS[skin].split
    ]


@functools.cache
def _generated(split: str) -> tuple[str, ...]:
    texts = []
    for vocabulary, skin, combination_split in _own_combinations(split):
        start = SEED_RANGES[combination_split].start
        for seed in range(start, start + GENERATED_PER_COMBINATION):
            texts.append(build_task(build_world(vocabulary, skin, seed)).text)
            standing = build_task(build_world(vocabulary, skin, seed, RULES_PARAMS), RULES_PARAMS)
            texts += [standing.text, standing.rules_text]
    return tuple(texts)


@functools.cache
def _results(split: str) -> tuple[str, ...]:
    """Every tool result of every scripted agent, the result probe included, over the own combinations of ``split``."""
    texts = []
    for vocabulary, skin, combination_split in _own_combinations(split):
        start = SEED_RANGES[combination_split].start
        for seed in range(start, start + EPISODES_PER_COMBINATION):
            for agent in SCRIPTED_AGENTS:
                texts += [call.result for call in scripted_episode(agent, vocabulary, skin, seed).log.calls]
    return tuple(texts)


def _shingles(texts: list[str] | tuple[str, ...]) -> set[tuple[str, ...]]:
    found = set()
    for text in texts:
        for part in text.lower().split(_PLACEHOLDER):
            words = re.findall(r"[a-z0-9_'-]+", part)
            found |= {tuple(words[i : i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}
    return found


def _mentions(identifiers: set[str], texts: list[str] | tuple[str, ...]) -> list[str]:
    """Identifiers found as whole words. A match starts with the identifier's first word, so one whose first word
    never occurs is skipped without a search."""
    joined = "\n".join(sorted(set(texts))).lower()
    words = set(re.findall(r"[\w-]+", joined))
    found = []
    for identifier in sorted(identifiers):
        head = re.match(r"[\w-]+", identifier)
        if head is not None and head.group() not in words:
            continue
        if re.search(rf"(?<![\w-]){re.escape(identifier)}(?![\w-])", joined):
            found.append(identifier)
    return found


def test_every_skin_and_vocabulary_belongs_to_one_split():
    assert {v.split for v in VOCABULARIES.values()} == {s.split for s in SKINS.values()} == {"train", "eval"}
    assert all(VOCABULARIES[s.vocabulary].split == s.split for s in SKINS.values())


def test_training_and_eval_share_no_identifier_or_whole_value():
    assert _identifiers("train") & _identifiers("eval") == set()


def test_no_eval_identifier_appears_in_training_prose():
    assert _mentions(_identifiers("eval"), _prose("train")) == []


def test_no_eval_identifier_appears_in_generated_training_tasks():
    assert _mentions(_identifiers("eval"), _generated("train")) == []


def test_no_eval_identifier_appears_in_training_results():
    assert _mentions(_identifiers("eval"), _results("train")) == []


def test_no_eval_phrase_appears_in_training_prose():
    assert _shingles(_prose("eval")) & _shingles(_prose("train")) == set()


def test_no_eval_phrase_appears_in_generated_training_tasks():
    assert _shingles(_generated("eval")) & _shingles(_generated("train")) == set()


def test_no_eval_phrase_appears_in_training_results():
    assert _shingles(_results("eval")) & _shingles(_results("train")) == set()


def test_eval_results_use_only_the_listed_shared_words():
    for vocabulary in (v for v in VOCABULARIES.values() if v.split == "eval"):
        train, wording = RESULT_WORDINGS["records_api"], RESULT_WORDINGS[vocabulary.name]
        shared = {*train.keys.values(), *train.codes.values()} & {*wording.keys.values(), *wording.codes.values()}
        assert shared == set(SHARED_RESULT_KEYS), vocabulary.name


def test_the_checks_would_see_a_leak():
    leaked = _generated("train") + (f"Please call {VOCABULARIES['items_api'].tool('update').name}.",)
    assert _mentions(_identifiers("eval"), leaked) == ["set_column"]
    leaked_result = _results("train") + ('{"error": "on_hold"}',)
    assert _mentions(_identifiers("eval"), leaked_result) == ["on_hold"]
    sentence = max(_results("eval"), key=len)
    assert _shingles([sentence]) & _shingles(_results("train") + (sentence,))
    phrase = max(_prose("eval"), key=len)
    assert _shingles([phrase]) & _shingles(_prose("train") + [phrase])


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
