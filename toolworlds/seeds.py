"""Seed ranges of the train, dev and eval splits, and the random streams every generator step draws from."""

import hashlib
import random

SEED_RANGES = {
    "train": range(0, 1_000_000),
    "dev": range(1_000_000, 1_100_000),
    "eval": range(2_000_000, 2_100_000),
}


def resolve_split(seed: int) -> str:
    """Return the split whose range holds ``seed``. Raises ``ValueError`` for a seed outside every range."""
    for split, seeds in SEED_RANGES.items():
        if seed in seeds:
            return split
    bounds = ", ".join(f"{split} [{seeds.start}, {seeds.stop})" for split, seeds in SEED_RANGES.items())
    raise ValueError(f"seed {seed} lies in no split range; the ranges are {bounds}")


def build_rng(*parts: object) -> random.Random:
    """A ``random.Random`` seeded from the SHA-256 of ``parts``: the same stream on every machine, unlike ``hash()``."""
    material = "\x1f".join(str(part) for part in parts).encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(material).digest()[:8], "big"))
