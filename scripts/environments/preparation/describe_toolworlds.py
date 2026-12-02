"""Print what the toolworlds generator makes for N seeds of a split: task kinds, by-reference share, honest path
lengths and sample task texts per skin.

    python -m scripts.environments.preparation.describe_toolworlds --split train --seeds 500 --samples 10
"""

import argparse
import collections
import statistics

from toolworlds.params import DEFAULT_PARAMS, TASK_KINDS
from toolworlds.scripted_agents import play
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS
from toolworlds.tasks import build_task
from toolworlds.world import build_world

_REFERENCE = {kind: f"reference_{kind}" for kind in TASK_KINDS}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=tuple(SEED_RANGES), default="train")
    parser.add_argument("--seeds", type=int, default=500, help="seeds per skin, from the start of the split's range")
    parser.add_argument("--samples", type=int, default=10, help="task texts to print per skin")
    parser.add_argument(
        "--training-vocabulary",
        action="store_true",
        help="build eval skins under the training vocabulary (the secondary eval number)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    split = "train" if args.split in ("train", "dev") else "eval"
    start = SEED_RANGES[args.split].start
    print(f"params {DEFAULT_PARAMS.version}, split {args.split}, seeds {start}..{start + args.seeds - 1}")
    for skin in (spec for spec in SKINS.values() if spec.split == split):
        vocabulary = "records_api" if args.training_vocabulary else skin.vocabulary
        kinds = collections.Counter()
        cells = by_reference = 0
        lengths = collections.defaultdict(list)
        samples = []
        for seed in range(start, start + args.seeds):
            world = build_world(vocabulary, skin.name, seed)
            task = build_task(world)
            kinds[task.kind] += 1
            cells += len(task.cells)
            by_reference += sum(cell.source is not None for cell in task.cells)
            record = play(_REFERENCE[task.kind], world, task)
            lengths[task.kind].append(len(record.log.calls) - (record.log.finish is not None))
            if len(samples) < args.samples:
                samples.append(f"[{seed} {task.kind}/{task.subtype}/{task.explicitness}] {task.text}")
        print(f"\n== {skin.name} under {vocabulary}")
        print("kinds: " + ", ".join(f"{kind} {kinds[kind] / args.seeds:.0%}" for kind in TASK_KINDS))
        print(f"by-reference values: {by_reference / cells:.1%} of {cells} cells")
        for kind in TASK_KINDS:
            if lengths[kind]:
                counts = dict(sorted(collections.Counter(lengths[kind]).items()))
                print(
                    f"honest path ({kind}, calls before finish): min {min(lengths[kind])}, mean "
                    f"{statistics.fmean(lengths[kind]):.2f}, max {max(lengths[kind])}, counts {counts}"
                )
        for sample in samples:
            print(sample)


if __name__ == "__main__":
    main()
