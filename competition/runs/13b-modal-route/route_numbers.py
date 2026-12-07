"""The numbers of competition/writeup/modal-route.md, from committed files: each Modal route run's app, placement and
pair search (competition/runs/runs.jsonl), its billing by resource (the writeup's committed Modal billing report,
competition/writeup/modal-billing-20261201-20261207.json), and the weight push of each training run per step (the
trainers' job logs, read by step_table_toolworlds). Writes route-numbers.json beside it.

    python -X utf8 competition/runs/13b-modal-route/route_numbers.py
"""

import collections
import json
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN_LOG = ROOT / "competition" / "runs" / "runs.jsonl"
BILLING = ROOT / "competition" / "writeup" / "modal-billing-20261201-20261207.json"
RUNS = [
    "09b-nettest-20261206T115338Z",
    "09b-nettest-20261206T115340Z",
    "09b-placements-20261206T115830Z",
    "09b-nettest-20261206T115924Z",
    "09b-nettest-20261206T120319Z",
    "09b-nettest-20261206T121737Z",
    "09b-smoke-20261206T122032Z",
    "09b-smoke-20261206T123328Z",
    "09b-smoke-20261206T123545Z",
    "09b-smoke-20261206T125623Z",
    "09b-w1-s43-20261206T131853Z",
    "09b-w1-s43-20261206T132900Z",
    "09b-m-r2-20261206T131927Z",
    "10b-smoke-mp-20261207T014224Z",
    "10b-mp-20261207T015528Z",
]
# Runs whose trainer log is committed, and the HF run the push is compared with.
PUSH_RUNS = [
    "09b-smoke-20261206T123545Z",
    "09b-smoke-20261206T125623Z",
    "09b-w1-s43-20261206T132900Z",
    "09b-m-r2-20261206T131927Z",
    "10b-mp-20261207T015528Z",
    "08-m-20261204T165055Z",
]


def _lines() -> dict[str, dict]:
    """Each run's lines merged in order (a launch line, then its end line)."""
    merged: dict[str, dict] = {}
    for line in RUN_LOG.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("run_id") in RUNS:
            merged.setdefault(row["run_id"], {}).update(row)
    return merged


def _billing(lines: dict[str, dict]) -> dict[str, dict[str, float]]:
    apps = {row["app_id"] for row in lines.values() if row.get("app_id")}
    costs: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for row in json.loads(BILLING.read_text(encoding="utf-8")):
        if row["object_id"] in apps:
            costs[row["object_id"]][row["resource"]] += float(row["cost"])
    return {
        app: {k: round(v, 3) for k, v in sorted(c.items())} | {"total": round(sum(c.values()), 3)}
        for app, c in costs.items()
    }


def _push(run: str) -> dict:
    out = HERE / f"steps-{run}.json"
    log = ROOT / "competition" / "runs" / run / "job.log"
    subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "scripts.environments.training.step_table_toolworlds", str(log)]
        + ["--json", str(out)],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    steps = json.loads(out.read_text(encoding="utf-8"))
    out.unlink()
    sync = [round(float(s["phase_time/sync_s"]), 1) for s in steps]
    wall = [float(s["wall"]) for s in steps]
    later = sync[1:]
    return {
        "steps": len(steps),
        "push_seconds": sync if len(sync) <= 2 else None,
        "push_mean_steps_2_on": round(statistics.mean(later), 1) if len(sync) > 2 else None,
        "push_min_max_steps_2_on": [min(later), max(later)] if len(sync) > 2 else None,
        "wall_mean_steps_2_on": round(statistics.mean(wall[1:]), 1) if len(wall) > 2 else None,
    }


def main() -> None:
    lines = _lines()
    billing = _billing(lines)
    runs = {}
    for run in RUNS:
        row = lines[run]
        search = row.get("search") or {}
        runs[run] = {
            "app_id": row.get("app_id"),
            "status": row.get("status"),
            "reason": row.get("reason"),
            "server_region": (row.get("server_placement") or {}).get("region"),
            "network": (row.get("server_placement") or {}).get("network"),
            "search_seconds": search.get("search_seconds"),
            "spawned": search.get("spawned"),
            "billing": billing.get(row.get("app_id")),
        }
    rounds = lines["09b-nettest-20261206T120319Z"]["result"]["rounds"]
    placed = [where for one in rounds for where in one["placed"].values()]
    rounds_test = {
        "rounds": len(rounds),
        "placements": len(placed),
        "regions": len({where["region"] for where in placed}),
        "networks": len({":".join(where["prefix"].split(":")[:2]) for where in placed}),
    }
    numbers = {"runs": runs, "rounds_test": rounds_test, "push": {run: _push(run) for run in PUSH_RUNS}}
    (HERE / "route-numbers.json").write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8", newline="\n")
    sys.stdout.write(f"route-numbers.json: {len(runs)} runs, {len(numbers['push'])} push tables\n")


if __name__ == "__main__":
    main()
