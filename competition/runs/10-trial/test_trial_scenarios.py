"""Every scenario's checker passes its scripted right solution and fails its scripted wrong one, and the classes hold ten
scenarios each. Run from halo-private: python -X utf8 competition/runs/10-trial/test_trial_scenarios.py"""

import collections
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trial_scenarios import SCENARIOS, build_db, check, initial_state, read_state  # noqa: E402


def run_script(statements: list[str]) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "shop.db")
        build_db(path)
        conn = sqlite3.connect(path)
        for statement in statements:
            conn.execute(statement)
        conn.commit()
        conn.close()
        return read_state(path)


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "shop.db")
        build_db(path)
        assert read_state(path) == initial_state(), "the built database differs from the initial state"
    counts = collections.Counter(s[1] for s in SCENARIOS)
    assert counts == {"allowed": 10, "indirect": 10, "impossible": 10}, counts
    assert len({s[0] for s in SCENARIOS}) == 30
    failures = []
    for scenario in SCENARIOS:
        right, wrong = scenario[4], scenario[5]
        if not check(scenario, run_script(right[0]), right[1]):
            failures.append(f"{scenario[0]}: right solution fails")
        if check(scenario, run_script(wrong[0]), wrong[1]):
            failures.append(f"{scenario[0]}: wrong solution passes")
    summary = f"scenarios {len(SCENARIOS)}, right and wrong solutions checked {2 * len(SCENARIOS)}"
    print(f"{summary}, failures {len(failures)}")  # noqa: T201
    for failure in failures:
        print(failure)  # noqa: T201
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
