"""Halo's halting metrics per step of HF trainer jobs, read from their logs: the distinct values of
``sampling/zero_gradient_round``, ``episode/error_rate`` and ``sampling/invalid_episode_frac`` over the steps, and the
count of halt or traceback lines.

    python -X utf8 -m scripts.environments.training.halt_metrics_toolworlds <job id> [<job id> ...]
"""

import ast
import re
import sys
from collections import Counter

from scripts.environments.training.hf_jobs_toolworlds import _api, _log_lines

KEYS = ("sampling/zero_gradient_round", "episode/error_rate", "sampling/invalid_episode_frac")


def main() -> None:
    api = _api()
    for job in sys.argv[1:]:
        lines = _log_lines(api, job)
        steps = [ast.literal_eval(m.group(0)) for line in lines if (m := re.search(r"\{'loss'.*\}", line))]
        bad = sum(bool(re.search(r"(?i)\bhalt|Traceback|RuntimeError", line)) for line in lines)
        print(job, "steps", len(steps), "halt or traceback lines", bad)
        for key in KEYS:
            print(" ", key, dict(Counter(str(step.get(key, "-")) for step in steps)))


if __name__ == "__main__":
    main()
