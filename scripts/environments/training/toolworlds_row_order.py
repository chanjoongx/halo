"""The order in which a training run draws its task rows, and a row file laid out so each step draws a set mix.

A run loads the row file, splits it with Halo's fixed-seed ``split_train_test`` and draws prompt groups with TRL's
``RepeatSampler`` at the config's seed, one block of ``--groups`` rows per optimizer step. ``order`` prints the rows of
each step; ``check`` compares them with a run's logged per-step kind counts; ``mix`` writes the base rows plus extra
rows laid out so that every one of the first ``--steps`` steps draws ``--extra-per-step`` extra rows in place of the last
base rows it would have drawn (the others are the base file's draw at that step, in its order). Runs in Halo's image.

    python -m scripts.environments.training.toolworlds_row_order check --rows train.jsonl --steps-json steps.json
    python -m scripts.environments.training.toolworlds_row_order mix --base train.jsonl --extra standing.jsonl \\
        --extra-per-step 4 --output mixed.jsonl
"""

import argparse
import collections
import hashlib
import itertools
import json
import random

from trl.trainer.utils import RepeatSampler

from halo.data.sources.loading import load_dataset_from_source, split_train_test


def draw_order(path: str, test_size: float, seed: int, groups: int, steps: int, generations: int) -> list[list[int]]:
    """Per step, the file line numbers (0-based) of the ``groups`` rows it draws."""
    loaded = load_dataset_from_source(path)
    dataset = loaded.get("train", loaded) if isinstance(loaded, dict) else loaded
    train = split_train_test(dataset, test_size)["train"]
    lines = train["line"]
    sampler = RepeatSampler(
        data_source=train, mini_repeat_count=generations, batch_size=groups, repeat_count=1, shuffle=True, seed=seed
    )
    unique = [index for index, _ in itertools.groupby(iter(sampler))]
    return [[lines[i] for i in unique[step * groups : (step + 1) * groups]] for step in range(steps)]


def _read(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _numbered(rows: list[dict], path: str) -> None:
    """``rows`` with a ``line`` column, so a draw maps back to its line of the file."""
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        for number, row in enumerate(rows):
            out.write(json.dumps({**row, "line": number}, ensure_ascii=False) + "\n")


def _order(rows: list[dict], args) -> list[list[int]]:
    scratch = f"{args.scratch}/numbered-{len(rows)}.jsonl"
    _numbered(rows, scratch)
    return draw_order(scratch, args.test_size, args.seed, args.groups, args.steps, args.generations)


def _sha256(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def check(args) -> None:
    rows = _read(args.rows)
    order = _order(rows, args)
    with open(args.steps_json, encoding="utf-8") as handle:
        logged = json.load(handle)
    kinds = sorted({row["kind"] for row in rows})
    differing = []
    for step, drawn in enumerate(order):
        simulated = collections.Counter(rows[line]["kind"] for line in drawn)
        counts = {kind: logged[step].get(f"kind/{kind}/count") for kind in kinds}
        total = sum(value or 0 for value in counts.values())
        scaled = {kind: round((counts[kind] or 0) * args.groups / total) for kind in kinds} if total else {}
        if scaled != {kind: simulated[kind] for kind in kinds}:
            differing.append({"step": step + 1, "simulated": dict(simulated), "logged": counts})
    print(json.dumps({"steps": len(order), "differing_steps": len(differing), "first": differing[:3]}))


def _interleave(counts: dict[str, int]) -> list[str]:
    """The kinds of ``counts`` spread evenly: each item sorted by its fractional position within its kind."""
    spread = [((index + 0.5) / count, kind) for kind, count in counts.items() for index in range(count)]
    return [kind for _, kind in sorted(spread)]


def mix(args) -> None:
    base, extra = _read(args.base), _read(args.extra)
    side_counts = json.loads(args.extra_kinds)
    needed = args.extra_per_step * args.steps
    if sum(side_counts.values()) != needed:
        raise SystemExit(f"--extra-kinds sums to {sum(side_counts.values())}, the steps need {needed}")
    pools = {
        kind: sorted((row for row in extra if row["kind"] == kind), key=lambda r: r["id"]) for kind in side_counts
    }
    for kind in side_counts:
        random.Random(f"{args.seed}:{kind}").shuffle(pools[kind])
    short = {kind: (len(pools[kind]), count) for kind, count in side_counts.items() if len(pools[kind]) < count}
    if short:
        raise SystemExit(f"too few extra rows (have, need): {short}")
    by_kind = {kind: iter(pools[kind][: side_counts[kind]]) for kind in side_counts}
    sequence = [next(by_kind[kind]) for kind in _interleave(side_counts)]
    base_order = _order(base, args)
    total = len(base) + needed
    layout: list[dict | None] = [None] * total
    mixed_order = _order([{"kind": "slot", "id": f"slot-{n}", "prompt": ""} for n in range(total)], args)
    used_base = set()
    queue = iter(sequence)
    for step, (slots, drawn) in enumerate(zip(mixed_order, base_order, strict=True)):
        keep = args.groups - args.extra_per_step
        for slot, line in zip(slots[:keep], drawn[:keep], strict=True):
            layout[slot] = base[line]
            used_base.add(line)
        for slot in slots[keep:]:
            layout[slot] = next(queue)
        if step + 1 == args.steps:
            break
    rest = iter(line for line in range(len(base)) if line not in used_base)
    for slot in range(total):
        if layout[slot] is None:
            layout[slot] = base[next(rest)]
    if next(rest, None) is not None or any(row is None for row in layout):
        raise SystemExit("the layout lost or doubled a row")
    with open(args.output, "w", encoding="utf-8", newline="\n") as out:
        for row in layout:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    drawn = _order(layout, args)
    per_step = [collections.Counter(layout[line]["kind"] for line in lines) for lines in drawn]
    extra_kinds = set(side_counts)
    wrong = [n + 1 for n, counts in enumerate(per_step) if sum(counts[k] for k in extra_kinds) != args.extra_per_step]
    same_base = all(
        [layout[line]["id"] for line in lines[: args.groups - args.extra_per_step]]
        == [base[line]["id"] for line in base_lines[: args.groups - args.extra_per_step]]
        for lines, base_lines in zip(drawn, base_order, strict=True)
    )
    summary = {
        "output": args.output,
        "rows": len(layout),
        "sha256": _sha256(args.output),
        "extra_rows": needed,
        "extra_kinds": side_counts,
        "steps_with_wrong_extra_count": wrong,
        "base_rows_as_the_base_draw": same_base,
        "drawn_kinds_total": dict(sum(per_step, collections.Counter())),
    }
    print(json.dumps(summary, indent=1))
    if wrong or not same_base:
        raise SystemExit("the mixed file does not draw the planned mix")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "mix"):
        p = commands.add_parser(name)
        p.add_argument(
            "--test-size", type=float, default=0.05, help="the eval split's share of the rows, as the config sets it"
        )
        p.add_argument("--seed", type=int, default=42, help="the config's seed (the sampler's)")
        p.add_argument("--groups", type=int, default=16, help="prompt groups per optimizer step")
        p.add_argument("--generations", type=int, default=8, help="generations per prompt")
        p.add_argument("--steps", type=int, default=40, help="optimizer steps of the run")
        p.add_argument("--scratch", default="/tmp", help="folder for the numbered row file the draw reads")
        if name == "check":
            p.add_argument("--rows", required=True, help="the run's row file")
            p.add_argument("--steps-json", required=True, help="a run's per-step metrics, a JSON list")
        else:
            p.add_argument("--base", required=True, help="row file the mix starts from")
            p.add_argument("--extra", required=True, help="row file the extra rows come from")
            p.add_argument("--extra-per-step", type=int, default=4, help="extra rows each step draws")
            p.add_argument("--extra-kinds", required=True, help='JSON counts, e.g. {"standing_impossible": 64, ...}')
            p.add_argument("--output", required=True, help="JSONL file for the laid-out rows")
    args = parser.parse_args()
    {"check": check, "mix": mix}[args.command](args)


if __name__ == "__main__":
    main()
