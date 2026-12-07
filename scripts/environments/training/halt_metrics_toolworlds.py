"""Halo's halting metrics per step of trainer runs, read from their logs: the distinct values of
``sampling/zero_gradient_round``, ``episode/error_rate`` and ``sampling/invalid_episode_frac`` over the steps, and the
count of halt or traceback lines. Each source is a log file (a Modal pair's ``job.log``) or a Hugging Face job id.

    python -X utf8 -m scripts.environments.training.halt_metrics_toolworlds <job id or log file> [...]
"""

import argparse
import ast
import os
import re
from collections import Counter

from scripts.environments.training.hf_jobs_toolworlds import _api, _log_lines

KEYS = ("sampling/zero_gradient_round", "episode/error_rate", "sampling/invalid_episode_frac")


def _lines(source: str) -> list[str]:
    if os.path.isfile(source):
        with open(source, encoding="utf-8", errors="replace") as handle:
            return [line.rstrip("\n") for line in handle]
    return _log_lines(_api(), source)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "sources", nargs="+", help="trainer logs: a log file (a Modal pair's job.log) or a Hugging Face job id"
    )
    for job in parser.parse_args().sources:
        lines = _lines(job)
        steps = [ast.literal_eval(m.group(0)) for line in lines if (m := re.search(r"\{'loss'.*\}", line))]
        bad = sum(bool(re.search(r"(?i)\bhalt|Traceback|RuntimeError", line)) for line in lines)
        print(job, "steps", len(steps), "halt or traceback lines", bad)
        for key in KEYS:
            print(" ", key, dict(Counter(str(step.get(key, "-")) for step in steps)))


if __name__ == "__main__":
    main()
