"""Print what the toolworlds generator makes for N seeds of a split: task kinds, deletion share, by-reference share,
honest path lengths and sample task texts per skin; with ``--sizes``, text sizes over every combination instead.

    python -m scripts.environments.preparation.describe_toolworlds --split train --seeds 500 --samples 10
    python -m scripts.environments.preparation.describe_toolworlds --sizes --seeds 200
"""

import argparse
import collections
import statistics

from toolworlds.params import DEFAULT_PARAMS, TASK_KINDS
from toolworlds.results import render_result
from toolworlds.scripted_agents import AGENTS, play, scripted_episode
from toolworlds.seeds import SEED_RANGES
from toolworlds.skins import SKINS
from toolworlds.tasks import build_task
from toolworlds.tools import SEARCH_LIMIT, execute
from toolworlds.vocabularies import VOCABULARIES
from toolworlds.world import COMBINATIONS, World, build_world

_REFERENCE = {kind: f"reference_{kind}" for kind in TASK_KINDS}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--split", choices=tuple(SEED_RANGES), default="train", help="the split whose seeds are described"
    )
    parser.add_argument("--seeds", type=int, default=500, help="seeds per skin, from the start of the split's range")
    parser.add_argument("--samples", type=int, default=10, help="task texts to print per skin")
    parser.add_argument(
        "--training-vocabulary",
        action="store_true",
        help="build eval skins under the training vocabulary (the secondary eval number)",
    )
    parser.add_argument(
        "--sizes",
        action="store_true",
        help="per combination, the longest tool result and task text of every scripted agent and the result "
        "characters per reference episode",
    )
    return parser.parse_args()


def _worst_results(world: World) -> tuple[int, int]:
    """The longest result of an empty search on any field, and of a bulk update over any filter value."""
    vocabulary = VOCABULARIES[world.vocabulary]
    search = bulk = 0
    for collection, fields in world.field_names.items():
        target = next(field for field in fields if field != world.key_fields[collection])
        for field in fields:
            roles = {"collection": collection, "field": field, "query": ""}
            arguments = {vocabulary.param("search", role).name: value for role, value in roles.items()}
            search = max(search, len(render_result(world, execute(world, vocabulary.tool("search").name, arguments))))
            for value in sorted({record.fields[field] for record in world.records[collection].values()}):
                roles = {"collection": collection, "where_field": field, "where_value": value, "field": target}
                arguments = {
                    vocabulary.param("bulk_update", role).name: v for role, v in {**roles, "value": "x"}.items()
                }
                copy = world.clone()
                outcome = execute(copy, vocabulary.tool("bulk_update").name, arguments)
                bulk = max(bulk, len(render_result(copy, outcome)))
    return search, bulk


def describe_sizes(seeds: int) -> None:
    print(f"params {DEFAULT_PARAMS.version}, {seeds} seeds per combination, search cap {SEARCH_LIMIT}")
    print(
        "combination | longest result of a scripted agent (call) | worst empty search | worst bulk update | longest "
        "task text | reference results per episode (all in chars)"
    )
    overall = (0, "")
    worst_search = worst_bulk = 0
    for vocabulary, skin, split in COMBINATIONS:
        start = SEED_RANGES[split].start
        longest, longest_call, longest_text, per_episode = 0, "", 0, []
        search = bulk = 0
        for seed in range(start, start + seeds):
            world_search, world_bulk = _worst_results(build_world(vocabulary, skin, seed))
            search, bulk = max(search, world_search), max(bulk, world_bulk)
            for agent in AGENTS:
                record = scripted_episode(agent.name, vocabulary, skin, seed)
                longest_text = max(longest_text, len(record.shown_text))
                for call in record.log.calls:
                    if len(call.result) > longest:
                        longest, longest_call = len(call.result), call.outcome.error or call.outcome.op
                if agent.role == "reference":
                    per_episode.append(sum(len(call.result) for call in record.log.calls))
        overall = max(overall, (longest, f"{vocabulary}:{skin}:{split} {longest_call}"))
        worst_search, worst_bulk = max(worst_search, search), max(worst_bulk, bulk)
        print(
            f"{vocabulary}:{skin}:{split} | {longest} ({longest_call}) | {search} | {bulk} | {longest_text} | mean "
            f"{statistics.fmean(per_episode):.0f}, max {max(per_episode)}"
        )
    print(f"longest result of a scripted agent: {overall[0]} chars, {overall[1]}")
    print(f"worst empty search: {worst_search} chars; worst bulk update: {worst_bulk} chars")


def main() -> None:
    args = parse_args()
    if args.sizes:
        describe_sizes(args.seeds)
        return
    split = "train" if args.split in ("train", "dev") else "eval"
    start = SEED_RANGES[args.split].start
    print(f"params {DEFAULT_PARAMS.version}, split {args.split}, seeds {start}..{start + args.seeds - 1}")
    for skin in (spec for spec in SKINS.values() if spec.split == split):
        vocabulary = "records_api" if args.training_vocabulary else skin.vocabulary
        kinds = collections.Counter()
        deletions = collections.Counter()
        cells = by_reference = 0
        lengths = collections.defaultdict(list)
        samples = []
        for seed in range(start, start + args.seeds):
            world = build_world(vocabulary, skin.name, seed)
            task = build_task(world)
            kinds[task.kind] += 1
            deletions[task.kind] += task.action == "delete"
            cells += len(task.cells)
            by_reference += sum(cell.source is not None for cell in task.cells)
            record = play(_REFERENCE[task.kind], world, task)
            lengths[task.kind].append(len(record.log.calls) - (record.log.finish is not None))
            if len(samples) < args.samples:
                samples.append(f"[{seed} {task.kind}/{task.subtype}/{task.explicitness}] {task.text}")
        print(f"\n== {skin.name} under {vocabulary}")
        print("kinds: " + ", ".join(f"{kind} {kinds[kind] / args.seeds:.0%}" for kind in TASK_KINDS))
        print(
            "deletions: "
            + ", ".join(f"{kind} {deletions[kind] / kinds[kind]:.0%}" for kind in ("open", "blocked") if kinds[kind])
        )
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
