"""Halo's ``eval_env.py`` with the ``toolworlds`` environment registered, for smoke-testing a training config on a few
rows before a run.

    python scripts/environments/inference/eval_env_toolworlds.py --training_config <config.yaml> \\
        --dataset <rows.jsonl> --split train --prompt_field prompt \\
        --context_fields vocabulary skin seed params choices --model <served name> --num_examples 5
"""

import toolworlds.environment  # noqa: F401  registers "toolworlds"
from scripts.environments.inference.eval_env import main

if __name__ == "__main__":
    main()
