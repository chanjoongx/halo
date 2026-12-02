"""Write toolworlds task rows as JSONL: one split and one vocabulary per file, one task per world seed.

Each row holds the shown text under ``prompt``, the task kind, and the flat columns that rebuild the task
(``toolworlds.rows``). A training config names those columns in ``context_fields``.

    python -m scripts.environments.preparation.write_toolworlds_tasks --split train --tasks-per-skin 2000 \\
        --output data/toolworlds/train.records_api.jsonl
    python -m scripts.environments.preparation.write_toolworlds_tasks --split eval --vocabulary items_api \\
        --tasks-per-skin 100 --output data/toolworlds/eval.items_api.jsonl
"""

import argparse
import collections
import json
import os

from toolworlds.rows import generate_rows, load_params, seed_block, split_skins
from toolworlds.seeds import SEED_RANGES
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=tuple(SEED_RANGES), required=True)
    parser.add_argument("--vocabulary", choices=tuple(VOCABULARIES), default=TRAINING_VOCABULARY)
    parser.add_argument("--tasks-per-skin", type=int, required=True)
    parser.add_argument("--seed-start", type=int, default=None, help="first world seed (default: the split's first)")
    parser.add_argument("--params", default=None, help="JSON file with a parameter set (default: the package's)")
    parser.add_argument("--output", required=True, help="the JSONL file to write")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    params = load_params(args.params)
    skins = split_skins(args.split, args.vocabulary)
    if not skins:
        raise SystemExit(f"no skin makes a {args.split} world under {args.vocabulary}")
    seeds = seed_block(args.split, args.tasks_per_skin, args.seed_start)
    rows = [row for skin in skins for row in generate_rows(args.vocabulary, skin, seeds, params)]
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    kinds = collections.Counter(row["kind"] for row in rows)
    print(f"{len(rows)} rows ({', '.join(skins)}; seeds {seeds.start}..{seeds.stop - 1}; params {params.version})")
    print("kinds: " + ", ".join(f"{kind} {count}" for kind, count in sorted(kinds.items())))


if __name__ == "__main__":
    main()
