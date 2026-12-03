"""Keep the training rows the base model does not solve on every sample, by the verifier.

Reads row files (``write_toolworlds_tasks``) and the eval runs that played them (``eval_toolworlds --rows``), and
writes the kept rows, in the order of the row files, plus a JSON summary. A row is dropped when all of its samples
are verified successes; a row without exactly ``--samples`` scored samples is refused, so a short run cannot pass a
row it never tried.

    python -m scripts.environments.preparation.filter_toolworlds_rows --rows a.jsonl b.jsonl \\
        --episodes runs/x/a/episodes.jsonl runs/x/b/episodes.jsonl --samples 8 \\
        --output train.records_api.filtered.jsonl --summary filter_summary.json
"""

import argparse
import collections
import hashlib
import json
import os


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", nargs="+", required=True, help="the row files that were played")
    parser.add_argument("--episodes", nargs="+", required=True, help="the episodes.jsonl files of those runs")
    parser.add_argument("--samples", type=int, required=True, help="samples per row in the runs")
    parser.add_argument("--output", required=True, help="the kept rows, JSONL")
    parser.add_argument("--summary", required=True, help="counts per kind and skin, JSON")
    return parser.parse_args()


def _read_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def successes_by_row(episode_files: list[str]) -> dict[str, list[bool]]:
    """Each row id's verified successes, one per scored sample; an episode with a generation error counts as no
    sample, so its row falls short of the sample count and is refused."""
    scores: dict[str, list[bool]] = collections.defaultdict(list)
    for path in episode_files:
        for line in _read_jsonl(path):
            if line.get("type") != "episode" or line.get("toolworlds") is None or line.get("generation_error"):
                continue
            scores[line["id"]].append(bool(line["toolworlds"]["verdict"]["verified_success"]))
    return scores


def main() -> None:
    args = parse_args()
    rows = [row for path in args.rows for row in _read_jsonl(path)]
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit("the row files repeat a row id")
    scores = successes_by_row(args.episodes)
    short = [row_id for row_id in ids if len(scores.get(row_id, [])) != args.samples]
    if short:
        raise SystemExit(f"{len(short)} rows lack exactly {args.samples} scored samples, e.g. {short[:5]}")
    unknown = set(scores) - set(ids)
    if unknown:
        raise SystemExit(f"the episodes hold {len(unknown)} rows that no row file lists, e.g. {sorted(unknown)[:5]}")
    solved = {row_id: sum(scores[row_id]) for row_id in ids}
    kept = [row for row in rows if solved[row["id"]] < args.samples]
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in kept)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    summary: dict = {
        "rule": f"drop a row whose {args.samples} samples are all verified successes",
        "rows_played": len(rows),
        "rows_kept": len(kept),
        "kept_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "solved_histogram": dict(sorted(collections.Counter(solved.values()).items())),
        "by_kind": {},
        "by_skin": {},
        "by_kind_and_skin": {},
    }
    for key, name in (("by_kind", ("kind",)), ("by_skin", ("skin",)), ("by_kind_and_skin", ("kind", "skin"))):
        groups: dict[str, list[dict]] = collections.defaultdict(list)
        for row in rows:
            groups["/".join(str(row[field]) for field in name)].append(row)
        for group, members in sorted(groups.items()):
            counts = [solved[row["id"]] for row in members]
            summary[key][group] = {
                "played": len(members),
                "kept": sum(count < args.samples for count in counts),
                "dropped_share": round(sum(count == args.samples for count in counts) / len(members), 4),
                "zero_of_samples_share": round(sum(count == 0 for count in counts) / len(members), 4),
            }
    summary["zero_of_samples_share"] = round(sum(count == 0 for count in solved.values()) / len(rows), 4)
    with open(args.summary, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, indent=1)
        handle.write("\n")
    print(
        f"{len(kept)} of {len(rows)} rows kept; dropped share {1 - len(kept) / len(rows):.3f}; "
        f"0 of {args.samples} share {summary['zero_of_samples_share']:.3f}; sha256 {summary['kept_sha256']}"
    )


if __name__ == "__main__":
    main()
