"""Stage 13c: Docker inside a Modal Sandbox. ``probe`` runs ``docker_sandbox_probe.sh`` in one Sandbox, on the VM runtime
or on gVisor with the alpha ``enable_docker`` option, with one GPU or none, and keeps its output: can a container see the
GPU, and can two containers on that Docker host reach each other the way ``competition/train.sh`` needs. The Sandbox
always gets a timeout and is terminated when the probe returns or fails.

    MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 MSYS_NO_PATHCONV=1 modal run \\
      -m scripts.environments.training.modal_docker_sandbox::probe --stage 13c --runtime vm --gpu L4

The output goes to ``competition/runs/<run id>/probe.log`` with ``result.json``, and the run log gets a line.
"""

import datetime
import json
import os
import sys
import time

import modal

from scripts.environments.inference.modal_toolworlds import COMMIT, RUN_LOG
from scripts.environments.training.hf_jobs_toolworlds import TRAINER_IMAGE, VLLM_IMAGE

PROBE = "/opt/toolworlds/docker_sandbox_probe.sh"
# Requested and capped, so the bound of a Sandbox at its timeout is known before it starts (CPU and memory bill on the
# larger of request and use).
CPU = (2.0, 4.0)
MEMORY_REQUEST_MIB = 8192
TOOLKIT_KEYRING = "/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg"

app = modal.App("toolworlds-docker-sandbox")
image = (
    modal.Image.from_registry("public.ecr.aws/docker/library/ubuntu:24.04")
    .env({"DEBIAN_FRONTEND": "noninteractive"})
    .apt_install("docker.io", "curl", "ca-certificates", "gnupg", "procps", "python3")
    .run_commands(
        f"curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor -o {TOOLKIT_KEYRING}",
        "curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list"
        f" | sed 's#deb https://#deb [signed-by={TOOLKIT_KEYRING}] https://#g'"
        " > /etc/apt/sources.list.d/nvidia-container-toolkit.list",
        "apt-get update && apt-get install -y nvidia-container-toolkit",
    )
    .add_local_file(os.path.join("scripts", "environments", "training", "docker_sandbox_probe.sh"), PROBE)
)


@app.local_entrypoint()
def probe(
    stage: str,
    runtime: str,
    gpu: str = "none",
    enable_docker: bool = False,
    pull_images: bool = False,
    memory_limit_mib: int = 16384,
    timeout: int = 900,
) -> None:
    """One Sandbox: ``--runtime vm|gvisor``, ``--gpu <Modal GPU>|none``, ``--enable-docker`` for the alpha option,
    ``--pull-images`` to pull both Halo images (timed, with the memory read around each) and start the vLLM one
    twice without a GPU, ``--memory-limit-mib`` caps the memory, ``--timeout`` in seconds."""
    started = datetime.datetime.now(datetime.UTC)
    label = f"{runtime}-{gpu.lower()}" + ("-enable-docker" if enable_docker else "")
    run_id = f"{stage}-docker-probe-{label}-{started:%Y%m%dT%H%M%SZ}"
    print(f"run {run_id}, app {app.app_id}", flush=True)
    options = {
        "app": app,
        "image": image,
        "timeout": timeout,
        "runtime": runtime,
        "cpu": CPU,
        "memory": (MEMORY_REQUEST_MIB, memory_limit_mib),
    }
    if gpu != "none":
        options["gpu"] = gpu
    if enable_docker:
        options["experimental_options"] = {"enable_docker": True}
    record = {"sandbox_id": None, "error": None, "exec_returncode": None, "sandbox_returncode": None, "output": ""}
    sandbox = None
    began = time.monotonic()
    try:
        sandbox = modal.Sandbox.create("sleep", "infinity", **options)
        record["sandbox_id"] = sandbox.object_id
        env = {
            "PROBE_GPU": "0" if gpu == "none" else "1",
            "PROBE_VLLM_IMAGE": VLLM_IMAGE if pull_images else "",
            "PROBE_TRAIN_IMAGE": TRAINER_IMAGE if pull_images else "",
        }
        process = sandbox.exec("bash", PROBE, env=env, timeout=timeout - 60)
        # Streamed line by line, so the output up to a Sandbox that dies mid-probe is kept.
        lines = []
        try:
            for text in process.stdout:
                lines.append(text)
                print(text, end="", flush=True)
            record["exec_returncode"] = process.wait()
        finally:
            record["output"] = "".join(lines)
    except Exception as exc:  # noqa: BLE001 - a refused or failed Sandbox is a result of the probe, kept as such
        record["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if sandbox is not None:
            record["sandbox_returncode"] = sandbox.poll()
            sandbox.terminate()
    seconds = round(time.monotonic() - began, 1)
    ended = datetime.datetime.now(datetime.UTC)
    folder = os.path.join("competition", "runs", run_id)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "probe.log"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(record["output"] or f"no output: {record['error']}\n")
    steps = {}
    for line in record["output"].splitlines():
        if line.startswith("== exit "):
            name, _, code = line[8:].rpartition(" ")
            steps[name] = int(code) if code.lstrip("-").isdigit() else code
    summary = {k: record[k] for k in ("sandbox_id", "error", "exec_returncode", "sandbox_returncode")} | {
        "steps": steps,
        "seconds": seconds,
    }
    with open(os.path.join(folder, "result.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, indent=1)
        handle.write("\n")
    line = {
        "run_id": run_id,
        "stage": stage,
        "kind": "docker-sandbox-probe",
        "commit": COMMIT,
        "command": "MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 MSYS_NO_PATHCONV=1 modal " + " ".join(sys.argv[1:]),
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "sandbox_id": record["sandbox_id"],
        "runtime": runtime,
        "gpu_request": gpu,
        "enable_docker": enable_docker,
        "cpu": list(CPU),
        "memory_mib": [MEMORY_REQUEST_MIB, memory_limit_mib],
        "timeout_seconds": timeout,
        "error": record["error"],
        "steps": steps,
        "started_utc": started.isoformat(timespec="seconds"),
        "ended_utc": ended.isoformat(timespec="seconds"),
        "wall_seconds": round((ended - started).total_seconds(), 1),
        "cost_usd": None,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    print(json.dumps(summary, indent=1))
