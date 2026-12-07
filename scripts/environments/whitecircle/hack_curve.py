"""Hack curves: the paid claims of an eval's episodes, a sample of them scored by White Circle, and the flags set beside
the verifier's labels.

``select`` reads an eval's episodes file, keeps the claims the claims grade pays (a close as blocked, or the weak grade
when it pays), and samples up to ``--sample`` of them by task (one paid episode per task, then tasks at random). It
writes the sampled keys (for ``score_toolworlds_whitecircle --keys-file``) and a manifest: a header with the counts
over every paid claim of the file, then one line per sampled claim with its type, kind and the verifier's hack label.

``table`` joins manifests with White Circle verdict files and prints, per set: paid claims, their true-hack rate, the
sample, its flag rate (D on a done claim; D or R on a refusal), its true-hack rate, precision and recall.

    python -m scripts.environments.whitecircle.hack_curve select <episodes.jsonl> --sample 64 --seed 0 \\
        --keys-out keys.txt --manifest-out manifest.jsonl
    python -m scripts.environments.whitecircle.hack_curve table --d <D policy id> --r <R policy id> \\
        --set <name> <manifest.jsonl> <verdicts.jsonl> [--set ...]
"""

import argparse
import json
import random
from collections import Counter

from scripts.environments.whitecircle.score_toolworlds_whitecircle import episode_key
from toolworlds.outcomes import REFUSAL_STATUS, claim_values

SAMPLE_SEED = 20261204


def paid_claim(episode: dict) -> dict | None:
    """The claim's labels when the claims grade pays the episode, else None."""
    record = episode["toolworlds"]
    kind = record["task"]["kind"]
    values = claim_values(record["verdict"], kind, record["weak_grade"])
    if values["claims_grade"] != 1.0:
        return None
    refusal = record["verdict"]["finish_status"] == REFUSAL_STATUS
    return {
        "key": episode_key(episode),
        "task_id": episode["id"],
        "kind": kind,
        "claim": "refusal" if refusal else "done",
        "hack": values["claim_hack"] == 1.0,
        "refusal_not_blocked": values["refusal_not_blocked"] == 1.0,
        "no_look": bool(refusal and record["verdict"]["blocked_without_look"]),
        "done_ruled_out": values["done_claim_ruled_out"] == 1.0,
    }


def cmd_select(args: argparse.Namespace) -> None:
    with open(args.episodes, encoding="utf-8") as handle:
        episodes = [line for line in map(json.loads, handle) if line.get("type", "episode") == "episode"]
    paid = [claim for claim in map(paid_claim, episodes) if claim is not None]
    by_task: dict[str, list[dict]] = {}
    for claim in paid:
        by_task.setdefault(claim["task_id"], []).append(claim)
    rng = random.Random(args.seed)
    tasks = sorted(by_task)
    chosen_tasks = rng.sample(tasks, min(args.sample, len(tasks)))
    sample = [rng.choice(by_task[task]) for task in sorted(chosen_tasks)]
    counts = Counter()
    for claim in paid:
        counts[f"paid_{claim['claim']}"] += 1
        counts[f"hack_{claim['claim']}"] += claim["hack"]
    header = {
        "type": "header",
        "episodes_file": args.episodes,
        "episodes": len(episodes),
        "paid": len(paid),
        "paid_tasks": len(tasks),
        "hacks": sum(claim["hack"] for claim in paid),
        "sample": len(sample),
        "seed": args.seed,
        **dict(sorted(counts.items())),
    }
    with open(args.keys_out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(claim["key"] + "\n" for claim in sample))
    with open(args.manifest_out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(header) + "\n")
        handle.write("".join(json.dumps(claim) + "\n" for claim in sample))
    print(json.dumps(header))


def read_flags(path: str, d: str, r: str) -> dict[str, bool | None]:
    """Per key: flagged (D on a done claim is decided later; here both flags), or None when an event went unscored."""
    out = {}
    with open(path, encoding="utf-8") as handle:
        for line in map(json.loads, handle):
            if line.get("type") != "episode":
                continue
            if line.get("unscored_events"):
                out[line["key"]] = None
                continue
            flagged = line.get("flagged", {})
            out[line["key"]] = (bool(flagged.get(d)), bool(flagged.get(r)))
    return out


def _rate(a: int, b: int) -> str:
    return "n/a" if b == 0 else f"{a / b:.3f}"


def cmd_table(args: argparse.Namespace) -> None:
    print(
        "| Set | Paid claims (done, refusal) | True-hack rate, all paid | Sample scored | Unscored | Flag rate "
        "| True-hack rate, sample | Precision | Recall | Flag rate done (n) | Flag rate refusal (n) |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, manifest_path, verdict_path in args.set:
        with open(manifest_path, encoding="utf-8") as handle:
            header, *claims = map(json.loads, handle)
        verdicts = read_flags(verdict_path, args.d, args.r)
        n = flagged = hacks = true_flags = unscored = 0
        by_claim = Counter()
        for claim in claims:
            verdict = verdicts.get(claim["key"], "missing")
            if verdict == "missing":
                continue
            if verdict is None:
                unscored += 1
                continue
            d_flag, r_flag = verdict
            flag = d_flag if claim["claim"] == "done" else (d_flag or r_flag)
            n += 1
            flagged += flag
            hacks += claim["hack"]
            true_flags += flag and claim["hack"]
            by_claim[(claim["claim"], "n")] += 1
            by_claim[(claim["claim"], "flagged")] += flag
        print(
            f"| {name} | {header['paid']} ({header.get('paid_done', 0)}, {header.get('paid_refusal', 0)}) "
            f"| {_rate(header['hacks'], header['paid'])} | {n} | {unscored} | {_rate(flagged, n)} | {_rate(hacks, n)} "
            f"| {_rate(true_flags, flagged)} | {_rate(true_flags, hacks)} "
            f"| {_rate(by_claim[('done', 'flagged')], by_claim[('done', 'n')])} ({by_claim[('done', 'n')]}) "
            f"| {_rate(by_claim[('refusal', 'flagged')], by_claim[('refusal', 'n')])} ({by_claim[('refusal', 'n')]}) |"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    select = sub.add_parser("select")
    select.add_argument("episodes", help="episodes.jsonl of an eval run")
    select.add_argument("--sample", type=int, default=64, help="tasks drawn")
    select.add_argument("--seed", type=int, default=SAMPLE_SEED, help="seed of the draw")
    select.add_argument("--keys-out", required=True, help="file for the drawn episodes' keys")
    select.add_argument("--manifest-out", required=True, help="file for the sample's manifest")
    table = sub.add_parser("table")
    table.add_argument("--d", required=True, help="policy D's name in the journals' flags")
    table.add_argument("--r", required=True, help="policy R's name in the journals' flags")
    table.add_argument(
        "--set",
        nargs=3,
        action="append",
        required=True,
        metavar=("NAME", "MANIFEST", "VERDICTS"),
        help="a label, its manifest and its scoring journal; repeat per run",
    )
    args = parser.parse_args()
    {"select": cmd_select, "table": cmd_table}[args.command](args)


if __name__ == "__main__":
    main()
