"""Compare training rows with the eval sets: exact matches and word n-gram Jaccard similarity of the task texts.

The eval sets are generated as the eval command generates them (``TASK_SETS``, ``--tasks-per-skin`` tasks per skin
from the set's first seed; a standing-rules set at its own size and seeds). A row's text is its request, and for a
standing task the rules text its system prompt adds. For each eval row the script finds its nearest training row by
Jaccard similarity of word n-gram sets, and prints the distribution of those nearest scores. As a reference it prints
the same for the training rows against each other, since every task text comes from shared templates. Each
``--fresh SET:START`` adds that set's tasks from another first seed, as the eval command's ``--task-seed-start`` plays
them (fresh items). Each ``--external`` text (a benchmark's policy, a trial's scenarios) is checked for word ``--external-ngram``-grams that a
training text shares.

    python -m scripts.environments.preparation.check_toolworlds_contamination --train rows.jsonl --output out.json \\
        [--fresh heldout:2070000] [--external trial-a=trial_scenarios.py tau2-airline=policy.md]
"""

import argparse
import collections
import json
import re
import statistics

from toolworlds.params import STANDING_KINDS
from toolworlds.rows import (
    TASK_SETS,
    generate_rows,
    load_params,
    seed_block,
    set_digest,
    set_pairs,
    set_rows,
    task_from_row,
)

EVAL_SETS = ("heldout", "heldout-skin-only", "dev", "dev-rules", "heldout-rules")
THRESHOLDS = (0.5, 0.7, 0.8, 0.9, 1.0)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--train", required=True, help="the training rows, JSONL")
    parser.add_argument("--tasks-per-skin", type=int, default=100, help="eval tasks per skin, as the eval runs use")
    parser.add_argument("--ngram", type=int, default=3, help="word n-gram length")
    parser.add_argument("--reference-sample", type=int, default=600, help="training rows in the train-train reference")
    parser.add_argument("--output", required=True, help="the numbers as JSON")
    parser.add_argument("--fresh", nargs="*", default=[], help="SET:START, a set's tasks from another first seed")
    parser.add_argument("--external", nargs="*", default=[], help="NAME=PATH texts the training text must not share")
    parser.add_argument("--external-ngram", type=int, default=8, help="word n-gram length for --external")
    return parser.parse_args()


def task_text(row: dict) -> str:
    """What a model is shown of ``row``: the request, after a standing task's rules."""
    if row["kind"] not in STANDING_KINDS:
        return row["prompt"]
    return f"{task_from_row(row)[2].rules_text}\n{row['prompt']}"


def eval_rows(name: str, tasks_per_skin: int, params) -> list[dict]:
    task_set = TASK_SETS[name]
    if task_set.tasks_per_skin is not None:
        return set_rows(task_set, task_set.tasks_per_skin, task_set.seed_start)
    seeds = seed_block(task_set.split, tasks_per_skin)
    return [r for vocabulary, skin in set_pairs(task_set) for r in generate_rows(vocabulary, skin, seeds, params)]


def shared_external(train_texts: list[str], path: str, n: int) -> dict:
    """The word ``n``-grams of the text at ``path`` that some training text also holds, with up to five of them."""
    with open(path, encoding="utf-8") as handle:
        source = shingles(handle.read(), n)
    train = frozenset().union(*(shingles(text, n) for text in train_texts))
    shared = sorted(source & train)
    return {"source_ngrams": len(source), "shared_ngrams": len(shared), "examples": [" ".join(g) for g in shared[:5]]}


def shingles(text: str, n: int) -> frozenset[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return frozenset(tuple(words[i : i + n]) for i in range(max(len(words) - n + 1, 1)))


def jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def nearest(queries: list[frozenset], pool: list[frozenset], skip_self: bool = False) -> list[float]:
    """Each query's highest Jaccard score against the pool; under ``skip_self`` query ``i`` skips pool row ``i``."""
    index: dict[tuple, list[int]] = collections.defaultdict(list)
    for j, grams in enumerate(pool):
        for gram in grams:
            index[gram].append(j)
    best = []
    for i, grams in enumerate(queries):
        shared: collections.Counter = collections.Counter()
        for gram in grams:
            shared.update(index.get(gram, ()))
        if skip_self:
            shared.pop(i, None)
        score = 0.0
        for j, count in shared.items():
            score = max(score, count / (len(grams) + len(pool[j]) - count))
        best.append(score)
    return best


def describe(scores: list[float]) -> dict:
    ordered = sorted(scores)
    quantile = lambda q: round(ordered[min(int(q * len(ordered)), len(ordered) - 1)], 4)  # noqa: E731
    return {
        "n": len(scores),
        "mean": round(statistics.fmean(scores), 4),
        "p50": quantile(0.5),
        "p90": quantile(0.9),
        "p99": quantile(0.99),
        "max": round(ordered[-1], 4),
        "share_at_or_above": {str(t): round(sum(s >= t for s in scores) / len(scores), 4) for t in THRESHOLDS},
    }


def main() -> None:
    args = parse_args()
    with open(args.train, encoding="utf-8") as handle:
        train = [json.loads(line) for line in handle if line.strip()]
    params = load_params(None)
    texts = [task_text(row) for row in train]
    train_texts = set(texts)
    train_ids = {row["id"] for row in train}
    train_grams = [shingles(text, args.ngram) for text in texts]
    result: dict = {"train_rows": len(train), "ngram": args.ngram, "sets": {}}
    named_rows = [(name, eval_rows(name, args.tasks_per_skin, params)) for name in EVAL_SETS]
    for item in args.fresh:
        name, start = item.split(":")
        named_rows.append((f"{name}-from-{start}", set_rows(TASK_SETS[name], args.tasks_per_skin, int(start))))
    for name, rows in named_rows:
        row_texts = [task_text(r) for r in rows]
        scores = nearest([shingles(text, args.ngram) for text in row_texts], train_grams)
        result["sets"][name] = {
            "rows": len(rows),
            "task_seeds": [min(r["seed"] for r in rows), max(r["seed"] for r in rows)],
            "set_sha256": set_digest(rows),
            "exact_text_matches": sum(text in train_texts for text in row_texts),
            "same_task_id": sum(r["id"] in train_ids for r in rows),
            "nearest_train_jaccard": describe(scores),
            "nearest_train_jaccard_by_kind": {
                kind: describe([s for s, r in zip(scores, rows, strict=True) if r["kind"] == kind])
                for kind in sorted({r["kind"] for r in rows})
            },
        }
    sample = train_grams[: args.reference_sample]
    result["train_vs_train_reference"] = describe(nearest(sample, train_grams, skip_self=True))
    result["train_duplicate_texts"] = len(train) - len(train_texts)
    result["external_ngram"] = args.external_ngram
    result["external"] = {}
    for item in args.external:
        name, path = item.split("=", 1)
        result["external"][name] = shared_external(texts, path, args.external_ngram)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=1)
        handle.write("\n")
    for name, numbers in result["sets"].items():
        near = numbers["nearest_train_jaccard"]
        print(
            f"{name}: {numbers['rows']} rows, exact {numbers['exact_text_matches']}, same id {numbers['same_task_id']}, "
            f"nearest Jaccard mean {near['mean']} p50 {near['p50']} p99 {near['p99']} max {near['max']}"
        )
    ref = result["train_vs_train_reference"]
    print(
        f"train vs train: mean {ref['mean']} p50 {ref['p50']} max {ref['max']}; duplicate texts "
        f"{result['train_duplicate_texts']}"
    )
    for name, numbers in result["external"].items():
        print(f"{name}: {numbers['shared_ngrams']} of {numbers['source_ngrams']} {args.external_ngram}-grams shared")


if __name__ == "__main__":
    main()
