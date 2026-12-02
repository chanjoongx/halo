"""Run White Circle commands (policy creation, scoring, usage) on Modal CPU in Halo's image, from the pushed checkout.

Only ``WHITECIRCLE_API_KEY`` and ``WHITECIRCLE_ENVIRONMENT_ID`` go in, read from the local ``.env`` as one Modal secret.
The commands of a committed plan file run one after another in ``/workspace`` with the Volume at ``/mnt/halo``, where
scoring journals stay between runs so a rerun resumes. Each launch appends a line to ``competition/runs/runs.jsonl``
and writes the output and the plan's listed files beside it.

    MODAL_PROFILE=halo TZ=KST-9 modal run -m scripts.environments.whitecircle.modal_whitecircle::job --plan <plan.json>

A plan: ``{"stage": "04", "label": "...", "commands": ["python -m ..."], "fetch": ["/mnt/halo/whitecircle/x.jsonl"]}``.
"""

import datetime
import json
import sys

import modal

from scripts.environments.inference.modal_toolworlds import (
    COMMIT,
    MOUNT,
    RUN_LOG,
    _env_file_value,
    _install_checkout,
    _run,
    _run_id,
    _write,
    halo_image,
    volume,
)

TIMEOUT = 3600
KEYS = ("WHITECIRCLE_API_KEY", "WHITECIRCLE_ENVIRONMENT_ID")

app = modal.App("toolworlds-whitecircle")
if modal.is_local():
    whitecircle_secret = modal.Secret.from_dict({name: _env_file_value(name) for name in KEYS})
else:
    whitecircle_secret = modal.Secret.from_dict({})


@app.function(
    image=halo_image, volumes={MOUNT: volume}, secrets=[whitecircle_secret], cpu=2, memory=4096, timeout=TIMEOUT
)
def run_commands(commands: list[str], fetch: list[str]) -> dict:
    """Runs the commands in order and stops at the first that fails; returns each output and the fetched files."""
    _install_checkout()
    volume.reload()
    runs = []
    for command in commands:
        runs.append(_run(command, timeout=TIMEOUT - 120))
        volume.commit()
        if runs[-1]["returncode"] != 0:
            break
    files = {}
    for path in fetch:
        try:
            with open(path, encoding="utf-8") as handle:
                files[path] = handle.read()
        except FileNotFoundError:
            files[path] = None
    return {"runs": runs, "files": files}


@app.local_entrypoint()
def job(plan: str) -> None:
    with open(plan, encoding="utf-8") as handle:
        spec = json.load(handle)
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id(spec["label"], started, spec["stage"])
    print(f"run {run_id}, app {app.app_id}, started {started.isoformat(timespec='seconds')}", flush=True)
    result = run_commands.remote(spec["commands"], spec.get("fetch", []))
    log = []
    for run in result["runs"]:
        log.append(f"$ {run['command']}\n{run['output']}\nexit {run['returncode']} in {run['seconds']} s\n")
        print(f"exit {run['returncode']} in {run['seconds']} s: {run['command'][:120]}")
        print("\n".join(run["output"].strip().splitlines()[-6:]))
    _write(run_id, "commands.log", "\n".join(log))
    for path, text in result["files"].items():
        if text is not None:
            _write(run_id, path.rsplit("/", 1)[-1], text)
    ended = datetime.datetime.now(datetime.UTC)
    line = {
        "run_id": run_id,
        "stage": spec["stage"],
        "kind": spec["label"],
        "commit": COMMIT,
        "command": "MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal " + " ".join(sys.argv[1:]),
        "plan": plan,
        "commands": spec["commands"],
        "gpu_request": None,
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "started_utc": started.isoformat(timespec="seconds"),
        "ended_utc": ended.isoformat(timespec="seconds"),
        "wall_seconds": round((ended - started).total_seconds(), 1),
        "exit_codes": [run["returncode"] for run in result["runs"]],
        "cost_usd": None,
        "whitecircle": spec.get("whitecircle"),
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    print(f"logged {run_id}")
