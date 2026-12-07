"""Write toolworlds task rows as JSONL: one split and one vocabulary per file, one task per world seed.

Each row holds the shown text under ``prompt``, the task kind, and the flat columns that rebuild the task
(``toolworlds.rows``). A training config names those columns in ``context_fields``.

    python -m scripts.environments.preparation.write_toolworlds_tasks --split train --tasks-per-skin 2000 \\
        --output data/toolworlds/train.records_api.jsonl
    python -m scripts.environments.preparation.write_toolworlds_tasks --split eval --vocabulary items_api \\
        --tasks-per-skin 100 --output data/toolworlds/eval.items_api.jsonl

``--set`` writes a named set as the eval command builds it (its size and first seed unless given) and prints its
``set_digest``; ``--seed-start`` moves it onto other seeds of its split.

    python -m scripts.environments.preparation.write_toolworlds_tasks --set heldout --output heldout.jsonl
"""

import argparse
import collections
import json
import os

from toolworlds.rows import TASK_SETS, generate_rows, load_params, seed_block, set_digest, set_rows, split_skins
from toolworlds.seeds import SEED_RANGES
from toolworlds.vocabularies import TRAINING_VOCABULARY, VOCABULARIES


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--set",
        choices=tuple(name for name in TASK_SETS if name != "train"),
        default=None,
        help="a named eval set, with its own seeds, size and params",
    )
    parser.add_argument("--split", choices=tuple(SEED_RANGES), default=None, help="required without --set")
    parser.add_argument("--vocabulary", choices=tuple(VOCABULARIES), default=None, help="default: the training one")
    parser.add_argument("--tasks-per-skin", type=int, default=None, help="required with --split; --set: its own size")
    parser.add_argument("--seed-start", type=int, default=None, help="first world seed (default: the split's first)")
    parser.add_argument("--params", default=None, help="JSON file with a parameter set (default: the package's)")
    parser.add_argument("--output", required=True, help="the JSONL file to write")
    return parser.parse_args()


def _named_set_rows(args: argparse.Namespace) -> tuple[list[dict], str]:
    """The rows of ``--set`` with the eval command's defaults: the set's own size, else 100, from its first seed."""
    if args.split or args.vocabulary or args.params:
        raise SystemExit(
            "--set fixes the split, the vocabularies and the params: drop --split, --vocabulary, --params"
        )
    task_set = TASK_SETS[args.set]
    per_skin = args.tasks_per_skin or task_set.tasks_per_skin or 100
    start = task_set.seed_start if args.seed_start is None else args.seed_start
    seeds = seed_block(task_set.split, per_skin, start)
    rows = set_rows(task_set, per_skin, seeds.start)
    return rows, f"set {args.set}; seeds {seeds.start}..{seeds.stop - 1}; params {task_set.params.version}"


def _split_rows(args: argparse.Namespace) -> tuple[list[dict], str]:
    if not args.split or not args.tasks_per_skin:
        raise SystemExit("without --set, give --split and --tasks-per-skin")
    vocabulary = args.vocabulary or TRAINING_VOCABULARY
    params = load_params(args.params)
    skins = split_skins(args.split, vocabulary)
    if not skins:
        raise SystemExit(f"no skin makes a {args.split} world under {vocabulary}")
    seeds = seed_block(args.split, args.tasks_per_skin, args.seed_start)
    rows = [row for skin in skins for row in generate_rows(vocabulary, skin, seeds, params)]
    return rows, f"{', '.join(skins)}; seeds {seeds.start}..{seeds.stop - 1}; params {params.version}"


def main() -> None:
    args = parse_args()
    rows, described = _named_set_rows(args) if args.set else _split_rows(args)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    kinds = collections.Counter(row["kind"] for row in rows)
    print(f"{len(rows)} rows ({described})")
    print("kinds: " + ", ".join(f"{kind} {count}" for kind, count in sorted(kinds.items())))
    if args.set:
        print(f"set_digest {set_digest(rows)}")


if __name__ == "__main__":
    main()
