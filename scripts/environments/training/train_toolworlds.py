"""Halo's environmental GRPO script with the ``toolworlds`` environment registered in the training process.

The trainer resolves ``environment_type`` against the factories registered where it runs and sends that factory to
each Ray actor, so the registering import has to happen before the stock script's ``main``.

    torchrun --nproc_per_node=1 scripts/environments/training/train_toolworlds.py <config.yaml>
"""

import toolworlds.environment  # noqa: F401  registers "toolworlds"
from halo.entrypoints.script import with_distributed_teardown
from scripts.training.grpo.environmental import main

if __name__ == "__main__":
    with_distributed_teardown(main)()
