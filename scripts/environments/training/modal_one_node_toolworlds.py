"""Stage 13b's one-node smoke of ``competition/train.sh`` on Modal: one container with two H200s runs the script's
process mode, the server on GPU 1 and the trainer on GPU 0. Modal runs no Docker, which the script's default mode uses,
so the container's image is Halo's training image with Halo's vLLM image's files copied in: its Python packages in a
venv of their own, its CUDA 13.0 toolkit and its patch folders; ``vllm_from_copied_image.sh`` starts that server with
the vLLM image's environment. Nothing is installed from elsewhere.

    TOOLWORLDS_ENV_FILE=<main checkout>/.env TOOLWORLDS_JUDGE_KEY=OPENAI_API_KEY=OPENAI_API_KEY_JOBS \\
      MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 MSYS_NO_PATHCONV=1 modal run \\
      -m scripts.environments.training.modal_one_node_toolworlds::smoke --stage 13b --label openai \\
      --trainer-args "--max_steps=2 --save_steps=1"

The run's outputs stay on the Volume under ``runs/<run id>``; the script's log, both process logs and a summary go to
``competition/runs/<run id>/`` and the run log gets a line.
"""

import datetime
import json
import os
import shlex
import subprocess
import sys
import time

import modal

from scripts.environments.inference.modal_toolworlds import (
    _ARCHIVE,
    CHECKOUT_ARCHIVE,
    COMMIT,
    MOUNT,
    RUN_LOG,
    _env_file_value,
    _install_checkout,
    hf_secret,
    volume,
)
from scripts.environments.training.hf_jobs_toolworlds import TRAINER_IMAGE, VLLM_IMAGE

GPU = "H200:2"
VENV = "/opt/vllm-venv"
SITE = f"{VENV}/lib/python3.12/site-packages"
VLLM_SITE = "/usr/local/lib/python3.12/dist-packages"
# A process log above this size keeps its first and last lines only in the repo (the files stay whole on the Volume).
KEEP_BYTES = 4_000_000

app = modal.App("toolworlds-one-node")
image = (
    modal.Image.from_registry(TRAINER_IMAGE)
    .entrypoint([])
    .run_commands(f"python3 -m venv --without-pip {VENV}")
    .dockerfile_commands(
        [
            f"COPY --from={VLLM_IMAGE} {VLLM_SITE} {SITE}",
            f"COPY --from={VLLM_IMAGE} /usr/local/cuda-13.0 /usr/local/cuda-13.0",
            f"COPY --from={VLLM_IMAGE} /opt/vllm_patches /opt/vllm_patches",
            f"COPY --from={VLLM_IMAGE} /opt/nccl_compat /opt/nccl_compat",
        ]
    )
    # The vLLM image's .pth files name its own site folder.
    .run_commands(f"sed -i 's#{VLLM_SITE}#{SITE}#g' {SITE}/*.pth")
    # `vllm` on PATH runs the wrapper from the checkout the function unpacks into /workspace.
    .run_commands(
        "echo '#!/bin/sh' > /usr/local/bin/vllm"
        " && echo 'exec bash /workspace/scripts/environments/training/vllm_from_copied_image.sh \"$@\"' >> /usr/local/bin/vllm"
        " && chmod +x /usr/local/bin/vllm"
    )
    .env({"PYTHONPATH": "/workspace", "HF_HOME": f"{MOUNT}/hf", "TOOLWORLDS_COMMIT": COMMIT})
)
if _ARCHIVE is not None:
    image = image.add_local_file(_ARCHIVE, CHECKOUT_ARCHIVE)

# TOOLWORLDS_JUDGE_KEY=NAME=ENV_NAME: the .env value of ENV_NAME as the container's NAME, the one judge key of the run.
_judge = os.environ.get("TOOLWORLDS_JUDGE_KEY", "")
JUDGE_NAME, _, _judge_env = _judge.partition("=")
if modal.is_local():
    if not (JUDGE_NAME and _judge_env):
        raise SystemExit("set TOOLWORLDS_JUDGE_KEY=NAME=ENV_NAME, such as OPENAI_API_KEY=OPENAI_API_KEY_JOBS")
    judge_secret = modal.Secret.from_dict({JUDGE_NAME: _env_file_value(_judge_env)})
else:
    judge_secret = modal.Secret.from_dict({})


def _keep(text: str) -> str:
    if len(text.encode("utf-8")) <= KEEP_BYTES:
        return text
    lines = text.splitlines()
    return "\n".join([*lines[:2000], f"[{len(lines) - 4000} lines left out here]", *lines[-2000:]]) + "\n"


@app.function(
    image=image,
    gpu=GPU,
    cpu=12.0,
    memory=131072,
    volumes={MOUNT: volume},
    secrets=[hf_secret, judge_secret],
    timeout=3600,
)
def smoke(run_id: str, trainer_args: list[str]) -> dict:
    """``bash competition/train.sh <Volume>/runs/<run_id> <trainer_args>`` in process mode; returns its log, both
    process logs, the output listing and what is still running after it."""
    _install_checkout()
    out = f"{MOUNT}/runs/{run_id}"
    gpus = subprocess.run(
        ["nvidia-smi", "--query-gpu=index,name,memory.total,driver_version", "--format=csv,noheader"],
        capture_output=True,
        text=True,
    ).stdout
    began = time.monotonic()
    done = subprocess.run(
        ["bash", "competition/train.sh", out, *trainer_args],
        cwd="/workspace",
        env={**os.environ, "TOOLWORLDS_LAUNCH": "process"},
        capture_output=True,
        text=True,
        timeout=3300,
    )
    seconds = round(time.monotonic() - began, 1)
    left = subprocess.run(
        ["bash", "-c", "pgrep -af 'vllm|torchrun|train_toolworlds' || true"], capture_output=True, text=True
    )
    listing = []
    for root, dirs, files in os.walk(out):
        dirs.sort()
        if "completions" in root.split(os.sep):
            continue
        for name in sorted(files):
            path = os.path.join(root, name)
            listing.append(f"{os.path.relpath(path, out)} {os.path.getsize(path)}")
    logs = {}
    for name in ("server.log", "trainer.log"):
        path = os.path.join(out, name)
        logs[name] = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as handle:
                logs[name] = handle.read()
    volume.commit()
    return {
        "gpus": gpus,
        "returncode": done.returncode,
        "seconds": seconds,
        "script_log": done.stdout + done.stderr,
        "logs": logs,
        "listing": listing,
        "still_running": left.stdout,
    }


@app.local_entrypoint()
def run(stage: str, label: str, trainer_args: str = "") -> None:
    """One smoke; writes its records into the checkout and a line into the run log."""
    started = datetime.datetime.now(datetime.UTC)
    run_id = f"{stage}-one-node-{label}-{started:%Y%m%dT%H%M%SZ}"
    print(f"run {run_id}, app {app.app_id}", flush=True)
    result = smoke.remote(run_id, shlex.split(trainer_args))
    ended = datetime.datetime.now(datetime.UTC)
    folder = os.path.join("competition", "runs", run_id)
    os.makedirs(folder, exist_ok=True)
    for name, text in (
        ("train-sh.log", result["script_log"]),
        ("server.log", _keep(result["logs"]["server.log"])),
        ("trainer.log", _keep(result["logs"]["trainer.log"])),
        ("outputs.txt", "\n".join(result["listing"]) + "\n"),
    ):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    line = {
        "run_id": run_id,
        "stage": stage,
        "kind": f"one-node-smoke-{label}",
        "commit": COMMIT,
        "command": "MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 "
        + f"TOOLWORLDS_JUDGE_KEY={JUDGE_NAME}=<.env name> modal "
        + " ".join(sys.argv[1:]),
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "gpu_request": GPU,
        "gpus": result["gpus"].strip().splitlines(),
        "seed": 42,
        "trainer_args": trainer_args,
        "judge_key": JUDGE_NAME,
        "returncode": result["returncode"],
        "script_seconds": result["seconds"],
        "still_running_after": result["still_running"].strip().splitlines(),
        "outputs": f"Volume halo-toolworlds runs/{run_id}",
        "started_utc": started.isoformat(timespec="seconds"),
        "ended_utc": ended.isoformat(timespec="seconds"),
        "wall_seconds": round((ended - started).total_seconds(), 1),
        "cost_usd": None,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    print(json.dumps({k: line[k] for k in ("run_id", "returncode", "script_seconds", "still_running_after")}))
    print("\n".join(result["script_log"].splitlines()[-25:]))
