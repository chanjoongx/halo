"""The general check reads GSM8K's final number as written, allocates the MMLU sample in proportion to the subjects,
gives paired bootstrap intervals that hold the true difference, and its items file is complete and consistent."""

import hashlib
import json

import pytest

from scripts.environments.inference.general_check import (
    ITEMS,
    _mmlu_allocation,
    _paired_bootstrap,
    _same_number,
    extract_final_number,
    mmlu_final_letter,
)


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("So the total is 5 + 13 = 18.\n\\boxed{18}", ("18", "boxed")),
        ("The cost is \\boxed{\\$1,250} in all, not 7.", ("1250", "boxed")),
        ("\\boxed{\\frac{3}{4}} is wrong here; \\boxed{2 \\times 9 = 18}", ("18", "boxed")),
        ("No box: she pays 3 dollars, then 42.5 in total.", ("42.5", "last_number")),
        ("\\boxed{x} and then 7", ("7", "last_number")),
        ("I cannot tell.", (None, "none")),
    ],
)
def test_the_final_number_is_the_last_boxed_one_else_the_last_one(reply, expected):
    assert extract_final_number(reply) == expected


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("Choices restated:\nA. 8\nB. 2\nC. 24\n...\n### Final Answer:\n**C. 24**\nAnswer: **C**", "C"),
        ("Option A is wrong because ... so the answer is (B).", "B"),
        ("The correct answer is: **B**\n\nOption D only covers later events, so not D.\n\n**B**", "B"),
        ("Correct choice is:  **D. False, True**", "D"),
        ("The answer is a tie between two readings, so I cannot pick.", None),
        ("A. 8 is too small, B. 2 too; it must be 24.", None),
        ("Final answer: D\n\nOn reflection the answer is C.", "C"),
    ],
)
def test_the_mmlu_letter_is_the_last_answer_statement(reply, expected):
    assert mmlu_final_letter(reply) == expected


def test_numbers_compare_by_value():
    assert _same_number("18.0", "18")
    assert not _same_number("18", "81")
    assert not _same_number(None, "18")


def test_the_mmlu_allocation_is_proportional_and_sums_to_the_total():
    sizes = {"a": 500, "b": 300, "c": 199, "d": 1}
    counts = _mmlu_allocation(sizes, 100)
    assert sum(counts.values()) == 100
    assert counts == {"a": 50, "b": 30, "c": 20, "d": 0}
    assert sum(_mmlu_allocation({"x": 1, "y": 1, "z": 1}, 2).values()) == 2


def test_the_paired_bootstrap_holds_the_difference_and_is_zero_for_equal_models():
    base = [{"accuracy": float(i % 5 != 0)} for i in range(1000)]
    better = [{"accuracy": 1.0} for _ in range(1000)]
    lo, hi = _paired_bootstrap(base, better, "accuracy", None, 2000, 0)
    assert lo < 0.2 < hi and lo > 0
    assert _paired_bootstrap(base, base, "accuracy", None, 500, 0) == (0.0, 0.0)


def test_instruction_level_intervals_resample_prompts_and_divide_sums():
    base = [{"inst_strict": (1, 2)} for _ in range(400)]
    model = [{"inst_strict": (2, 2)} for _ in range(400)]
    assert _paired_bootstrap(base, model, "inst_strict", None, 500, 0) == pytest.approx((0.5, 0.5))


def test_grouped_intervals_average_the_group_means():
    base = [{"category": g, "accuracy": 0.0} for g in ("p", "q") for _ in range(50)]
    model = [{"category": "p", "accuracy": 1.0} for _ in range(50)] + base[50:]
    assert _paired_bootstrap(base, model, "accuracy", ["p", "q"], 500, 0) == pytest.approx((0.5, 0.5))


def test_the_items_file_is_complete_and_consistent():
    with open(ITEMS, encoding="utf-8") as handle:
        items = json.load(handle)
    mmlu = items["mmlu"]
    assert len(mmlu["indices"]) == mmlu["items"] == sum(mmlu["per_subject"].values()) == 1000
    assert len(set(mmlu["indices"])) == 1000 and max(mmlu["indices"]) < mmlu["rows_in_split"]
    assert hashlib.sha256(json.dumps(mmlu["indices"]).encode()).hexdigest() == mmlu["indices_sha256"]
    assert sum(items["bfcl"]["categories"].values()) == items["bfcl"]["items"]
    assert list(items["models"])[0] == "base"
    for name, model in items["models"].items():
        if name != "base":
            assert len(model["adapter_model_sha256"]) == len(model["adapter_config_sha256"]) == 64
    for name in ("ifeval", "gsm8k", "mmlu"):
        assert len(items[name]["revision"]) == 40


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
