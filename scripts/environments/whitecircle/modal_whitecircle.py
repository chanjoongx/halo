"""Run White Circle and judge commands (policy creation, scoring, usage) on Modal CPU in Halo's image, from the pushed
checkout.

A plan names one service (``whitecircle`` by default, ``openrouter``, ``openai`` or ``nebius``), and only that service's
keys go in, read from the local ``.env`` as one Modal secret per service (``openai`` takes ``OPENAI_API_KEY_JOBS``, the
``halo`` project's key, under the name the judge reads for OpenAI's host). The commands of a committed plan file run one after
another in ``/workspace`` with the Volume at ``/mnt/halo``, where scoring journals stay between runs so a rerun resumes.
Each launch appends a line to ``competition/runs/runs.jsonl`` and writes the output and the plan's listed files beside
it.

    MODAL_PROFILE=halo TZ=KST-9 modal run --detach -m scripts.environments.whitecircle.modal_whitecircle::job --plan <plan.json>

The remote side keeps the run's record on the Volume (``runs/<run_id>.json``, rewritten after each command), so a run
launched with ``--detach`` finishes and can be logged after the local client is gone:
``modal run -m scripts.environments.whitecircle.modal_whitecircle::collect --run-id <run_id>``.

A plan: ``{"stage": "04", "label": "...", "service": "whitecircle", "commands": ["python -m ..."], "fetch": [...]}``.
"""

import datetime
import json
import os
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
SERVICE_KEYS = {
    "whitecircle": ("WHITECIRCLE_API_KEY", "WHITECIRCLE_ENVIRONMENT_ID"),
    "openrouter": ("OPENROUTER_API_KEY",),
    "nebius": ("NEBIUS_API_KEY",),
    "openai": ("OPENAI_API_KEY",),
    # Stage 13f: the trials' guarded runs call White Circle and the tau2 agent server.
    "guard": ("WHITECIRCLE_API_KEY", "WHITECIRCLE_ENVIRONMENT_ID"),
}
# A secret name whose value sits in .env under another name.
ENV_NAMES = {"OPENAI_API_KEY": "OPENAI_API_KEY_JOBS"}

app = modal.App("toolworlds-whitecircle")


def _present_keys(names: tuple[str, ...]) -> dict[str, str]:
    """The named keys that ``.env`` holds, never printed; a missing one is left out."""
    found = {}
    for name in names:
        try:
            found[name] = _env_file_value(ENV_NAMES.get(name, name))
        except SystemExit:
            continue
    return found


if modal.is_local():
    present = {service: _present_keys(names) for service, names in SERVICE_KEYS.items()}
else:
    present = {service: {} for service in SERVICE_KEYS}
secrets = {service: modal.Secret.from_dict(values) for service, values in present.items()}
# The tau2 agent server's key, read from the local file TAU2_SERVER_KEY_FILE names (outside the repo), never printed.
TAU2_KEY_FILE = os.environ.get("TAU2_SERVER_KEY_FILE", "") if modal.is_local() else ""
# The workspace's Modal proxy token, which the server requires, from the local file TAU2_PROXY_TOKEN_FILE names (the JSON
# `modal workspace proxy-tokens create --json` prints), as TAU2_PROXY_TOKEN for the runners (tau2_proxy.py).
TAU2_PROXY_FILE = os.environ.get("TAU2_PROXY_TOKEN_FILE", "") if modal.is_local() else ""
tau2_values = {}
if TAU2_KEY_FILE:
    with open(TAU2_KEY_FILE, encoding="utf-8") as key_file:
        tau2_values["TAU2_SERVER_KEY"] = key_file.read().strip()
if TAU2_PROXY_FILE:
    with open(TAU2_PROXY_FILE, encoding="utf-8") as proxy_file:
        proxy = json.load(proxy_file)
    tau2_values["TAU2_PROXY_TOKEN"] = f"{proxy['Modal-Key']}.{proxy['Modal-Secret']}"
secrets["tau2"] = modal.Secret.from_dict(tau2_values)
FUNCTION_SETTINGS = {"image": halo_image, "volumes": {MOUNT: volume}, "cpu": 2, "memory": 4096, "timeout": TIMEOUT}


def _record_path(run_id: str) -> str:
    return f"runs/{run_id}.json"


def run_commands(commands: list[str], fetch: list[str], record: dict) -> dict:
    """Runs the commands in order and stops at the first that fails; returns the run's record with each output and the
    fetched files, and keeps that record on the Volume after every command."""
    _install_checkout()
    volume.reload()
    record = {**record, "runs": [], "files": {}, "ended_utc": None}
    path = os.path.join(MOUNT, _record_path(record["run_id"]))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for command in commands:
        record["runs"].append(_run(command, timeout=TIMEOUT - 120))
        if record["runs"][-1]["returncode"] != 0 or len(record["runs"]) == len(commands):
            for fetched in fetch:
                try:
                    with open(fetched, encoding="utf-8") as handle:
                        record["files"][fetched] = handle.read()
                except FileNotFoundError:
                    record["files"][fetched] = None
            record["ended_utc"] = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(record, handle)
        volume.commit()
        if record["runs"][-1]["returncode"] != 0:
            break
    return record


@app.function(secrets=[secrets["whitecircle"]], **FUNCTION_SETTINGS)
def run_whitecircle(commands: list[str], fetch: list[str], record: dict) -> dict:
    return run_commands(commands, fetch, record)


@app.function(secrets=[secrets["openrouter"]], **FUNCTION_SETTINGS)
def run_openrouter(commands: list[str], fetch: list[str], record: dict) -> dict:
    return run_commands(commands, fetch, record)


@app.function(secrets=[secrets["nebius"]], **FUNCTION_SETTINGS)
def run_nebius(commands: list[str], fetch: list[str], record: dict) -> dict:
    return run_commands(commands, fetch, record)


@app.function(secrets=[secrets["openai"]], **FUNCTION_SETTINGS)
def run_openai(commands: list[str], fetch: list[str], record: dict) -> dict:
    return run_commands(commands, fetch, record)


# Up to ten trial runners at once, each with its MCP servers: more room than the scoring jobs.
@app.function(secrets=[secrets["whitecircle"], secrets["tau2"]], **{**FUNCTION_SETTINGS, "cpu": 4, "memory": 8192})
def run_guard(commands: list[str], fetch: list[str], record: dict) -> dict:
    return run_commands(commands, fetch, record)


RUNNERS = {
    "whitecircle": run_whitecircle,
    "openrouter": run_openrouter,
    "nebius": run_nebius,
    "openai": run_openai,
    "guard": run_guard,
}


def _log_record(record: dict) -> None:
    """Writes the record's outputs and fetched files beside the run log and appends its line to the run log."""
    run_id = record["run_id"]
    log = []
    for run in record["runs"]:
        log.append(f"$ {run['command']}\n{run['output']}\nexit {run['returncode']} in {run['seconds']} s\n")
        print(f"exit {run['returncode']} in {run['seconds']} s: {run['command'][:120]}")
        print("\n".join(run["output"].strip().splitlines()[-6:]))
    _write(run_id, "commands.log", "\n".join(log))
    for path, text in record["files"].items():
        if text is not None:
            _write(run_id, path.rsplit("/", 1)[-1], text)
    ended = record["ended_utc"]
    started = datetime.datetime.fromisoformat(record["started_utc"])
    line = {
        **{key: value for key, value in record.items() if key not in ("runs", "files", "ended_utc")},
        "ended_utc": ended,
        "wall_seconds": round((datetime.datetime.fromisoformat(ended) - started).total_seconds(), 1)
        if ended
        else None,
        "exit_codes": [run["returncode"] for run in record["runs"]],
        "cost_usd": None,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    print(f"logged {run_id}")


@app.local_entrypoint()
def job(plan: str) -> None:
    with open(plan, encoding="utf-8") as handle:
        spec = json.load(handle)
    started = datetime.datetime.now(datetime.UTC)
    service = spec.get("service", "whitecircle")
    missing = [name for name in SERVICE_KEYS[service] if name not in present[service]]
    if missing:
        raise SystemExit(f"{', '.join(missing)} empty or missing in .env; fill it and launch again")
    if service == "guard" and not (TAU2_KEY_FILE and TAU2_PROXY_FILE):
        raise SystemExit(
            "the guard service needs TAU2_SERVER_KEY_FILE (the tau2 agent server's key file) and TAU2_PROXY_TOKEN_FILE"
            " (the workspace's Modal proxy token, which the server requires)"
        )
    run_id = _run_id(spec["label"], started, spec["stage"])
    print(f"run {run_id}, app {app.app_id}, service {service}, started {started.isoformat(timespec='seconds')}")
    record = {
        "run_id": run_id,
        "stage": spec["stage"],
        "kind": spec["label"],
        "commit": COMMIT,
        "command": "MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal " + " ".join(sys.argv[1:]),
        "plan": plan,
        "service": service,
        "commands": spec["commands"],
        "gpu_request": None,
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "started_utc": started.isoformat(timespec="seconds"),
        "whitecircle": spec.get("whitecircle"),
    }
    _log_record(RUNNERS[service].remote(spec["commands"], spec.get("fetch", []), record))


@app.local_entrypoint()
def collect(run_id: str) -> None:
    """Logs a run whose local client went away, from the record its remote side kept on the Volume."""
    record = json.loads(b"".join(volume.read_file(_record_path(run_id))))
    if record["ended_utc"] is None:
        raise SystemExit(
            f"{run_id} has not finished: {len(record['runs'])} of {len(record['commands'])} commands done"
        )
    _log_record(record)
