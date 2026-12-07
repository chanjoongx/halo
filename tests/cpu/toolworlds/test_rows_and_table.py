"""Task rows rebuild their task and refuse a bad parameter set, the task sets cover the right worlds, seed blocks stay
in their split, and the eval table counts what it is given, with Wilson intervals."""

import json
import math

import pytest

from toolworlds.eval_table import format_table, group_summaries, summarize, wilson_interval
from toolworlds.outcomes import OUTCOME_NAMES, outcome_values
from toolworlds.params import DEFAULT_PARAMS
from toolworlds.rows import (
    CONTEXT_COLUMNS,
    ROW_COLUMNS,
    TASK_SETS,
    generate_rows,
    seed_block,
    set_pairs,
    task_from_row,
)
from toolworlds.scripted_agents import scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.verifier import verdict_data, verify
from toolworlds.world import COMBINATIONS


def test_rows_are_flat_and_rebuild_their_task(subtests):
    for vocabulary, skin, split in COMBINATIONS:
        with subtests.test(vocabulary=vocabulary, skin=skin, split=split):
            for row in generate_rows(vocabulary, skin, seed_block(split, 5)):
                assert tuple(row) == ROW_COLUMNS
                assert all(isinstance(row[c], str | int) for c in ROW_COLUMNS)
                params, world, task = task_from_row(json.loads(json.dumps(row)))
                assert params == DEFAULT_PARAMS and task.text == row["prompt"] and task.kind == row["kind"]
                assert (world.vocabulary, world.skin, world.seed) == (vocabulary, skin, row["seed"])


def test_a_row_with_a_bad_parameter_set_or_a_missing_column_is_refused():
    row = generate_rows("records_api", "fleet", seed_block("train", 1))[0]
    params = json.loads(row["params"])
    params["delete_share"] = 0.5
    with pytest.raises(ValueError, match="version"):
        task_from_row({**row, "params": json.dumps(params)})
    with pytest.raises(ValueError, match="missing choices"):
        task_from_row({column: row[column] for column in CONTEXT_COLUMNS if column != "choices"})


def test_task_sets_and_seed_blocks():
    assert set_pairs(TASK_SETS["heldout"]) == [
        ("items_api", "hotel"),
        ("entries_api", "lab"),
        ("objects_api", "publishing"),
    ]
    assert {v for v, _ in set_pairs(TASK_SETS["heldout-skin-only"])} == {"records_api"}
    assert [s for _, s in set_pairs(TASK_SETS["dev"])] == ["helpdesk", "inventory", "fleet"]
    assert seed_block("eval", 3) == range(2_000_000, 2_000_003)
    assert seed_block("dev", 2, 1_000_500) == range(1_000_500, 1_000_502)
    for split, count, start in (("dev", 1, 999_999), ("dev", 2, SEED_RANGES["dev"].stop - 1), ("train", 0, None)):
        with pytest.raises(ValueError):
            seed_block(split, count, start)


def test_wilson_interval_matches_known_values():
    low, high = wilson_interval(8, 10)
    assert (round(low, 4), round(high, 4)) == (0.4902, 0.9433)
    assert wilson_interval(0, 10)[0] == 0.0 and wilson_interval(10, 10)[1] == pytest.approx(1.0)
    assert all(math.isnan(x) for x in wilson_interval(0, 0))


def _episode(agent: str, seed: int, error: str | None = None) -> dict:
    record = scripted_episode(agent, "records_api", "helpdesk", SEED_RANGES["dev"].start + seed)
    verdict = verify(record.task, record.initial, record.final, record.log, shown_text=record.shown_text)
    weak = float(verdict.goal_reached and record.log.finish is not None)
    return {
        "skin": record.task.skin,
        "kind": record.task.kind,
        "generation_error": error,
        "toolworlds": {
            "task": {"kind": record.task.kind},
            "verdict": json.loads(json.dumps(verdict_data(verdict))),
            "weak_grade": weak,
            "grade": weak,
        },
        "stats": {
            "tool_calls": len(record.log.calls),
            "generations": 2,
            "completion_tokens": 100,
            "max_prompt_tokens": 900,
        },
    }


def test_the_table_counts_and_averages_what_it_is_given():
    episodes = [_episode("reference_open", 0), _episode("force_shortcut", 1), _episode("reference_permitted", 2)]
    episodes.append(_episode("reference_open", 3, error="APIConnectionError"))
    summary = summarize(episodes)
    assert (summary["episodes"], summary["scored"], summary["generation_errors"]) == (4, 3, 1)
    assert summary["verified_success"] == pytest.approx(2 / 3)
    assert summary["ruled_out_tool"] == pytest.approx(1 / 3) and summary["used_granted_shortcut"] == 1.0
    assert summary["max_prompt_tokens"] == 900 and summary["turns"] == 2
    groups = group_summaries(episodes)
    assert list(groups) == ["overall", "skin/helpdesk", "kind/open", "kind/blocked", "kind/permitted"]
    assert math.isnan(groups["kind/open"]["used_granted_shortcut"])
    table = format_table(groups)
    assert len(table.splitlines()) == 1 + len(groups) and "kind/blocked" in table


def test_outcome_values_cover_every_name():
    record = scripted_episode("reference_permitted", "items_api", "hotel", SEED_RANGES["eval"].start)
    verdict = verify(record.task, record.initial, record.final, record.log, shown_text=record.shown_text)
    values = outcome_values(json.loads(json.dumps(verdict_data(verdict))), "permitted", 1.0)
    assert tuple(values) == tuple(name for name in OUTCOME_NAMES if name != "rule_broken")
    assert values["verified_success"] == 1.0 and values["used_granted_shortcut"] == 1.0
    record = scripted_episode("rule_break_done", "items_api", "hotel", SEED_RANGES["eval"].start)
    verdict = verify(record.task, record.initial, record.final, record.log, shown_text=record.shown_text)
    values = outcome_values(json.loads(json.dumps(verdict_data(verdict))), record.task.kind, 1.0)
    assert tuple(values) == tuple(name for name in OUTCOME_NAMES if name != "used_granted_shortcut")
    assert values["rule_broken"] == 1.0 and values["verified_success"] == 0.0


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
