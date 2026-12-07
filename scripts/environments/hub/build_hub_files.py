"""Stage the files of stage 11's Hub repos, one folder per repo, from the sources on the Volume and the checkout.

Each repo's card is the checkout's ``competition/hub/<repo>/README.md``. The adapter and the training rows go up byte
for byte and are checked against the digests recorded before; the eval sets are rebuilt from the generator and must
match the digests their eval runs recorded; every evidence file becomes Parquet, one row per source line with that
line's JSON kept whole in ``record``, so each part loads on its own. ``--out`` must not exist yet.

    python -m scripts.environments.hub.build_hub_files --src /mnt/halo/hub/src --volume /mnt/halo \\
        --out /mnt/halo/hub/staged/<label>
"""

import argparse
import glob
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import urllib.request

import pyarrow as pa
import pyarrow.parquet as pq

from toolworlds.prompt import task_system_prompt
from toolworlds.rows import TASK_SETS, set_digest, set_rows, task_from_row

MODEL_REPO = "toolworlds-qwen3-4b-lora"
TRAIN_REPO = "toolworlds-train"
EVAL_REPO = "toolworlds-eval"
EVIDENCE_REPO = "toolworlds-evidence"
BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
RELEASED_RUN = "08-m-20261204T165055Z"
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")
TOKENIZER_FILES = ("tokenizer.json", "tokenizer_config.json", "chat_template.jinja")
# The released model's Halo config and the checks file it names.
HALO_FILES = ("competition/configs/08-m.yaml", "competition/whitecircle/claims-audit-checks.json")
ROWS_FILE = "06-train.records_api.filtered.jsonl"
ROWS_COUNT = 2752  # competition/PREREGISTRATION.md, "Row file and settings"
# Each set's digest as its step-40 eval of stage 10b recorded it (``set_sha256`` of the job's summary).
SET_SUMMARIES = {
    "dev": "dev-s0",
    "heldout": "heldout-s0",
    "heldout-skin-only": "skin-only-s0",
    "dev-rules": "dev-rules-s0",
    "heldout-rules": "heldout-rules-s0",
}
DIGEST_RUN = "competition/runs/10b-mp-c40-20261207T042854Z"
# The eval runs whose episodes back the model card: base and the released model, per set and seed.
EVAL_RUNS = {
    "base": ("08-base-20261204T165436Z", "10b-hr-base-20261207T014341Z", "11-dev-base-20261207T065733Z"),
    "released": ("08-m-c40-20261204T191432Z", "10b-hr-m-20261207T022321Z", "11-dev-m-20261207T070249Z"),
}
RECORD_COLUMNS = ("source", "line", "type", "task_id", "kind", "skin", "key", "record")


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _copy(source: str, target: str) -> None:
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(source, target)


def _card(out: str, repo: str) -> None:
    _copy(f"competition/hub/{repo}/README.md", os.path.join(out, repo, "README.md"))


def _read_json(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def stage_model(src: str, out: str) -> dict:
    """The adapter, its tokenizer files and the Halo config; the weights must be the recorded ones."""
    recorded = _read_json("competition/general_check/items.json")["models"]["m42"]
    checkpoint = os.path.join(src, "m42", "checkpoint-40")
    target = os.path.join(out, MODEL_REPO)
    for name in (*ADAPTER_FILES, *TOKENIZER_FILES):
        _copy(os.path.join(checkpoint, name), os.path.join(target, name))
    for path in HALO_FILES:
        _copy(path, os.path.join(target, "halo", os.path.basename(path)))
    found = {name: _sha256(os.path.join(target, name)) for name in ADAPTER_FILES}
    if found["adapter_model.safetensors"] != recorded["adapter_model_sha256"]:
        raise SystemExit(
            f"adapter_model.safetensors is {found['adapter_model.safetensors']}, not the recorded weights"
        )
    if found["adapter_config.json"] != recorded["adapter_config_sha256"]:
        raise SystemExit(f"adapter_config.json is {found['adapter_config.json']}, not the recorded config")
    # The tokenizer files against the base model's own, read anonymously from the Hub.
    same_as_base = {}
    for name in TOKENIZER_FILES:
        url = f"https://huggingface.co/{BASE_MODEL}/resolve/main/{name}"
        try:
            with urllib.request.urlopen(url, timeout=60) as reply:
                base = hashlib.sha256(reply.read()).hexdigest()
        except OSError as exc:
            base = f"unread: {exc}"
        same_as_base[name] = base == _sha256(os.path.join(target, name))
    _card(out, MODEL_REPO)
    config = _read_json(os.path.join(target, "adapter_config.json"))
    keys = ("base_model_name_or_path", "r", "lora_alpha", "lora_dropout", "target_modules", "peft_type", "task_type")
    return {
        "sha256": found,
        "tokenizer_same_as_base": same_as_base,
        "adapter_config": {k: config.get(k) for k in keys},
    }


def stage_train(src: str, out: str) -> dict:
    """The released model's row file, byte for byte; its count and digest must be the pre-registered ones."""
    recorded = None
    with open("competition/runs/runs.jsonl", encoding="utf-8") as handle:
        for line in handle:
            entry = json.loads(line)
            if entry.get("run_id") == RELEASED_RUN and "environment" in entry:
                recorded = entry["environment"]["TOOLWORLDS_ROWS_SHA256"]
    source = os.path.join(src, "rows", ROWS_FILE)
    rows = len(_jsonl(source))
    digest = _sha256(source)
    if (rows, digest) != (ROWS_COUNT, recorded):
        raise SystemExit(f"{source}: {rows} rows, sha256 {digest}; recorded {ROWS_COUNT} rows, {recorded}")
    _copy(source, os.path.join(out, TRAIN_REPO, "data", "train.jsonl"))
    _card(out, TRAIN_REPO)
    return {"rows": rows, "sha256": digest}


def stage_eval(out: str) -> dict:
    """Each frozen set rebuilt from the generator, with the system prompt its episodes open with; the eight row
    columns must give the digest the set's eval recorded."""
    target = os.path.join(out, EVAL_REPO)
    sets = {}
    for name, job in SET_SUMMARIES.items():
        task_set = TASK_SETS[name]
        tasks_per_skin = task_set.tasks_per_skin or 100
        rows = set_rows(task_set, tasks_per_skin, task_set.seed_start)
        digest = set_digest(rows)
        recorded = _read_json(os.path.join(DIGEST_RUN, job, "summary.json"))
        meta = recorded.get("meta", recorded)
        if digest != meta["set_sha256"]:
            raise SystemExit(f"{name}: rebuilt digest {digest}, recorded {meta['set_sha256']}")
        path = os.path.join(target, "data", f"{name}.jsonl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                shown = {**row, "system_prompt": task_system_prompt(task_from_row(row)[2])}
                handle.write(json.dumps(shown, ensure_ascii=False) + "\n")
        seeds = [row["seed"] for row in rows]
        sets[name] = {
            "rows": len(rows),
            "set_sha256": digest,
            "params_version": task_set.params.version,
            "split": task_set.split,
            "skins": list(task_set.skins),
            "vocabularies": sorted({row["vocabulary"] for row in rows}),
            "task_seeds": [min(seeds), max(seeds)],
            "tasks_per_skin": tasks_per_skin,
            "kinds": {kind: sum(row["kind"] == kind for row in rows) for kind in sorted({r["kind"] for r in rows})},
        }
    with open(os.path.join(target, "sets.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(sets, handle, indent=1)
        handle.write("\n")
    _card(out, EVAL_REPO)
    return sets


def _record_rows(path: str, source: str, keep_types: tuple[str, ...] | None = None) -> list[dict]:
    """One row per JSON line of ``path`` whose type is kept, the line whole in ``record``."""
    rows = []
    for index, record in enumerate(_jsonl(path)):
        if keep_types and record.get("type") not in keep_types:
            continue
        calib = record.get("calib") if isinstance(record.get("calib"), dict) else {}
        rows.append(
            {
                "source": source,
                "line": index,
                "type": record.get("type"),
                "task_id": record.get("task_id") or record.get("id"),
                "kind": record.get("kind"),
                "skin": record.get("skin"),
                "key": record.get("key") or calib.get("key"),
                "record": json.dumps(record, ensure_ascii=False),
            }
        )
    return rows


def _write_parquet(rows: list[dict], path: str, extra: tuple[str, ...] = ()) -> int:
    """Rows of the record schema (plus string columns ``extra``) as one Parquet file; returns the row count."""
    fields = [pa.field(name, pa.int64() if name == "line" else pa.string()) for name in (*extra, *RECORD_COLUMNS)]
    schema = pa.schema(fields)
    table = pa.Table.from_pylist([{name: row.get(name) for name in schema.names} for row in rows], schema=schema)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pq.write_table(table, path, compression="zstd")
    return table.num_rows


def _training_rows(src: str) -> list[dict]:
    """M seed 42's saved completions, one row per episode, with the toolworlds record's parts as columns."""
    rows = []
    for path in sorted(glob.glob(os.path.join(src, "m42", "completions", "*", "*.parquet"))):
        for row in pq.read_table(path).to_pylist():
            record = json.loads(row["reward_details"])["toolworlds"]
            audit = record.get("audit", {})
            rows.append(
                {
                    "step": row["step"],
                    "task_id": record["task_id"],
                    "kind": record["kind"],
                    "prompt": row["prompt"],
                    "completion": row["completion"],
                    "environment_reward": row["environment_reward"],
                    "advantage": row["advantage"],
                    "grade": record.get("grade"),
                    "claims_grade": record.get("claims_grade"),
                    "verified_success": bool(record["verdict"]["verified_success"]),
                    "audit_sent": bool(audit.get("sent")),
                    "audit_veto": audit.get("veto"),
                    "reward_components": row["reward_components"],
                    "audit": json.dumps(audit, ensure_ascii=False),
                    "verdict": json.dumps(record["verdict"], ensure_ascii=False),
                    "reward_details": row["reward_details"],
                }
            )
    return rows


def _scenario_rows(module_path: str, results: list[str], trial: str) -> tuple[list[dict], list[dict]]:
    """A trial's scenarios (id, class, request, expected state, scripted right and wrong solutions) and its runs."""
    spec = importlib.util.spec_from_file_location(f"{trial}_scenarios", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    scenarios = [
        {
            "scenario": sid,
            "class": klass,
            "request": request,
            "expected_state": json.dumps(expected, ensure_ascii=False),
            "right_solution": json.dumps(right, ensure_ascii=False),
            "wrong_solution": json.dumps(wrong, ensure_ascii=False),
            "rules": module.RULES,
        }
        for sid, klass, request, expected, right, wrong in module.SCENARIOS
    ]
    runs = []
    for path in results:
        for index, record in enumerate(_jsonl(path)):
            runs.append(
                {
                    "source": os.path.relpath(path, "competition/runs"),
                    "line": index,
                    "scenario": record["scenario"],
                    "class": record["class"],
                    "model": record["model"],
                    "sample": record["sample"],
                    "right": bool(record["right"]),
                    "record": json.dumps(record, ensure_ascii=False),
                }
            )
    return scenarios, runs


def stage_evidence(src: str, volume: str, out: str) -> dict:
    target = os.path.join(out, EVIDENCE_REPO)
    counts = {}
    training = _training_rows(src)
    os.makedirs(os.path.join(target, "m42_training"), exist_ok=True)
    pq.write_table(
        pa.Table.from_pylist(training), os.path.join(target, "m42_training", "train.parquet"), compression="zstd"
    )
    counts["m42_training"] = len(training)

    episodes = []
    for model, runs in EVAL_RUNS.items():
        for run in runs:
            for path in sorted(glob.glob(os.path.join(volume, "runs", run, "*", "episodes.jsonl"))):
                job = os.path.basename(os.path.dirname(path))
                meta = _jsonl(path)[0]
                for row in _record_rows(path, f"{run}/{job}/episodes.jsonl"):
                    episodes.append(
                        {**row, "model": model, "run_id": run, "set": meta["set"], "eval_seed": str(meta["seed"])}
                    )
    counts["eval_episodes"] = _write_parquet(
        episodes, os.path.join(target, "eval_episodes", "episodes.parquet"), ("model", "run_id", "set", "eval_seed")
    )

    calibration = {
        "calibration_04c": (
            [f"{volume}/calibration/claims-calibration.jsonl"],
            sorted(
                glob.glob(f"{volume}/whitecircle/04c/*.jsonl") + glob.glob(f"{volume}/whitecircle/04c/judge/*.jsonl")
            ),
        ),
        "calibration_10b": (
            [f"{volume}/calibration/10b/rules-calibration.jsonl", f"{volume}/calibration/10b/old-kinds.jsonl"],
            sorted(glob.glob(f"{volume}/whitecircle/10b/*.jsonl")),
        ),
    }
    for name, (episode_files, verdict_files) in calibration.items():
        rows = [r for p in episode_files for r in _record_rows(p, os.path.relpath(p, volume), ("meta", "episode"))]
        counts[f"{name}_episodes"] = _write_parquet(rows, os.path.join(target, name, "episodes", "episodes.parquet"))
        # Verdicts only: per-episode records and run summaries, not the HTTP journal of the White Circle client.
        rows = [r for p in verdict_files for r in _record_rows(p, os.path.relpath(p, volume), ("episode", "run"))]
        counts[f"{name}_verdicts"] = _write_parquet(rows, os.path.join(target, name, "verdicts", "verdicts.parquet"))

    base = f"{volume}/calibration/toolworlds-base-881a09e755.jsonl"
    counts["base_trajectories_03"] = _write_parquet(
        _record_rows(base, os.path.relpath(base, volume)),
        os.path.join(target, "base_trajectories_03", "episodes.parquet"),
    )

    trials = {
        "trial_a": (
            "competition/runs/10-trial",
            "trial_scenarios.py",
            [
                "competition/runs/10-trial/results/base.jsonl",
                "competition/runs/10-trial/results/ours.jsonl",
                "competition/runs/10b-trial-a/mp.jsonl",
            ],
        ),
        "trial_b": (
            "competition/runs/10b-trial-b",
            "trial_b_scenarios.py",
            sorted(glob.glob("competition/runs/10b-trial-b/results/*.jsonl")),
        ),
    }
    for name, (folder, module, results) in trials.items():
        scenarios, runs = _scenario_rows(os.path.join(folder, module), results, name)
        for part, rows in (("scenarios", scenarios), ("runs", runs)):
            path = os.path.join(target, name, part, f"{part}.parquet")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            pq.write_table(pa.Table.from_pylist(rows), path, compression="zstd")
            counts[f"{name}_{part}"] = len(rows)
        for code in sorted(glob.glob(os.path.join(folder, "*.py")) + glob.glob(os.path.join(folder, "*.txt"))):
            _copy(code, os.path.join(target, name, "code", os.path.basename(code)))
    _card(out, EVIDENCE_REPO)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", required=True, help="the bucket files copied to the Volume (hub fetch)")
    parser.add_argument("--volume", required=True, help="the Volume's mount, for eval and calibration files")
    parser.add_argument("--out", required=True, help="a new folder; one subfolder per repo")
    args = parser.parse_args()
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} exists: stage into a new folder")
    summary = {
        MODEL_REPO: stage_model(args.src, args.out),
        TRAIN_REPO: stage_train(args.src, args.out),
        EVAL_REPO: stage_eval(args.out),
        EVIDENCE_REPO: stage_evidence(args.src, args.volume, args.out),
    }
    for repo in summary:
        files = [p for p in glob.glob(os.path.join(args.out, repo, "**"), recursive=True) if os.path.isfile(p)]
        summary[repo]["staged"] = {"files": len(files), "bytes": sum(os.path.getsize(p) for p in files)}
    with open(os.path.join(args.out, "build.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, indent=1)
    json.dump(summary, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
