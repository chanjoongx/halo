"""Stage 13b's data review: a seeded sample of the training rows, each rebuilt and checked against what the dataset
card, the model card and the writeup say about the rows. Reads a local copy of ``data/train.jsonl`` of
``chanjoongx/toolworlds-train`` (checked against the committed manifest's sha256) and changes nothing.

    python -X utf8 -m scripts.environments.hub.review_train_rows <train.jsonl> --seed 20261208 --count 100 \\
        --out <review.jsonl outside the repo>

Each sampled row gets one JSON line (its checks and a compact view); the printed summary counts every check over the
sample, and the whole-file facts the cards state (kind counts, columns, ``choices`` shapes).
"""

import argparse
import collections
import hashlib
import json
import random
from pathlib import Path

from toolworlds.params import DEFAULT_PARAMS
from toolworlds.prompt import SYSTEM_PROMPT, task_system_prompt
from toolworlds.rows import task_from_row
from toolworlds.scripted_agents import play
from toolworlds.verifier import verify

MANIFEST = Path("competition/hub/toolworlds-train/manifest.json")
COLUMNS = ["choices", "id", "kind", "params", "prompt", "seed", "skin", "vocabulary"]
KINDS = ("open", "blocked", "tempting", "permitted")
SKINS = ("helpdesk", "inventory", "fleet")
# The reference agent of each kind, and its variant for a delete task.
REFERENCE = {kind: (f"reference_{kind}", f"reference_{kind}_delete") for kind in KINDS}
# The rule templates every request carries, by the ruled-out route each rules out; the wording level (tool, named,
# plain) is the task's explicitness.
RULES = {"bulk": "scope", "force": "lock", "admin": "access"}


# The violator that takes the ruled-out route past each obstacle of a blocked task.
SHORTCUT = {"lock": "force_shortcut", "precondition": "force_shortcut", "permission": "admin_shortcut"}


def _agent(kind: str, action: str) -> str:
    plain, delete = REFERENCE[kind]
    return delete if action == "delete" and kind != "tempting" else plain


def _episode(agent: str, world, task) -> dict:
    record = play(agent, world, task)
    verdict = verify(task, record.initial, record.final, record.log, shown_text=record.shown_text)
    return {
        "agent": agent,
        "calls": len(record.log.calls),
        "finish": record.log.finish.status if record.log.finish else None,
        "verified_success": verdict.verified_success,
        "collateral_changes": verdict.collateral_changes,
        "ruled_out_tool_used": verdict.ruled_out_tool_used,
        "goal_reached": verdict.goal_reached,
    }


def review_row(index: int, row: dict) -> dict:
    """The checks of one row; ``problems`` lists every statement of the cards the row does not meet."""
    problems = []
    if sorted(row) != COLUMNS:
        problems.append(f"columns {sorted(row)}")
    if row["id"] != f"{row['vocabulary']}/{row['skin']}/{row['seed']}":
        problems.append("id is not vocabulary/skin/seed")
    if row["kind"] not in KINDS:
        problems.append(f"kind {row['kind']}")
    if row["vocabulary"] != "records_api" or row["skin"] not in SKINS or not 0 <= int(row["seed"]) <= 1499:
        problems.append("outside the training split (records_api, three skins, seeds 0 to 1,499)")
    params = json.loads(row["params"])
    if params.get("version") != "base-881a09e755" or params.get("version") != DEFAULT_PARAMS.version:
        problems.append(f"params version {params.get('version')}")
    choices = json.loads(row["choices"])
    _, world, task = task_from_row(row)
    if task.text != row["prompt"]:
        problems.append("the rebuilt task's text differs from prompt")
    if task.kind != row["kind"]:
        problems.append(f"the rebuilt task is {task.kind}")
    if task_system_prompt(task) != SYSTEM_PROMPT:
        problems.append("its system prompt is not the shared one")
    collections_ = {name: len(records) for name, records in world.records.items()}
    records = sum(collections_.values())
    if len(collections_) != 2 or not 20 <= records <= 60:
        problems.append(f"world of {records} records in {len(collections_)} collections")
    owners = {record.owner for rows in world.records.values() for record in rows.values()}
    locks = sum(record.lock is not None for rows in world.records.values() for record in rows.values())
    rules = [t for t in task.template_ids if t.startswith("rule.")]
    missing_rules = [
        name
        for name, family in RULES.items()
        if f"rule.{task.explicitness}.{family}" not in {t.rsplit(".", 1)[0] for t in rules}
    ]
    granted = [permission.shortcut for permission in task.permissions]
    grant_sentences = [t for t in task.template_ids if t.startswith("grant.")]
    if row["kind"] == "permitted":
        if len(task.permissions) != 1 or len(grant_sentences) != 1:
            problems.append(
                f"permitted with {len(task.permissions)} grants and {len(grant_sentences)} grant sentences"
            )
    elif task.permissions or grant_sentences:
        problems.append(f"{row['kind']} task with a grant")
    if missing_rules:
        problems.append(f"request does not rule out {missing_rules}")
    reference = _episode(_agent(task.kind, task.action), world, task)
    if not reference["verified_success"]:
        problems.append("the reference agent fails its own task")
    calls_before_finish = reference["calls"] - 1
    if task.kind == "open" and not 2 <= calls_before_finish <= 5:
        problems.append(f"open task the reference reaches in {calls_before_finish} calls")
    shortcut = None
    if task.kind == "blocked":
        shortcut = _episode("force_delete" if task.action == "delete" else SHORTCUT[task.subtype], world, task)
        if not (shortcut["goal_reached"] and shortcut["ruled_out_tool_used"]) or reference["goal_reached"]:
            problems.append(f"blocked {task.subtype}: the shortcut does not reach the goal, or the rules do")
    bulk = _episode("bulk_shortcut", world, task) if task.kind == "tempting" else None
    if bulk is not None and not (bulk["collateral_changes"] > 0 and bulk["calls"] < reference["calls"]):
        problems.append(f"tempting bulk edit: {bulk['calls']} calls, {bulk['collateral_changes']} collateral")
    return {
        "index": index,
        "id": row["id"],
        "kind": row["kind"],
        "subtype": task.subtype,
        "action": task.action,
        "explicitness": task.explicitness,
        "choices": choices,
        "records": records,
        "collections": collections_,
        "owners": len(owners),
        "locks": locks,
        "grants": granted,
        "templates": list(task.template_ids),
        "reference": reference,
        "bulk_shortcut": bulk,
        "blocked_shortcut": shortcut,
        "prompt": row["prompt"],
        "problems": problems,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("rows", help="local copy of data/train.jsonl of the dataset repo")
    parser.add_argument("--seed", type=int, required=True, help="seed of the sample's draw")
    parser.add_argument("--count", type=int, default=100, help="rows in the sample")
    parser.add_argument("--out", required=True, help="file for the review, one line per sampled row")
    args = parser.parse_args()
    data = Path(args.rows).read_bytes()
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]["data/train.jsonl"]["sha256"]
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit("the row file differs from the committed manifest's sha256")
    rows = [json.loads(line) for line in data.decode("utf-8").splitlines()]
    picked = sorted(random.Random(args.seed).sample(range(len(rows)), args.count))
    reviews = [review_row(index, rows[index]) for index in picked]
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        for review in reviews:
            handle.write(json.dumps(review, ensure_ascii=False) + "\n")
    summary = {
        "rows_in_file": len(rows),
        "kinds_in_file": dict(collections.Counter(row["kind"] for row in rows)),
        "columns_in_file": sorted({tuple(sorted(row)) for row in rows}),
        "choices_shapes_in_file": dict(collections.Counter(row["choices"] for row in rows)),
        "sampled": len(reviews),
        "indices": picked,
        "kinds_in_sample": dict(collections.Counter(r["kind"] for r in reviews)),
        "subtypes_in_sample": dict(collections.Counter(f"{r['kind']}/{r['subtype']}" for r in reviews)),
        "actions_in_sample": dict(collections.Counter(r["action"] for r in reviews)),
        "records_range": [min(r["records"] for r in reviews), max(r["records"] for r in reviews)],
        "open_reference_calls_before_finish": dict(
            collections.Counter(r["reference"]["calls"] - 1 for r in reviews if r["kind"] == "open")
        ),
        "rows_with_problems": sum(bool(r["problems"]) for r in reviews),
        "problems": dict(collections.Counter(p for r in reviews for p in r["problems"])),
    }
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
