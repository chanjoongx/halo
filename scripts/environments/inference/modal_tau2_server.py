"""The agent server for tau2-bench (stage 10, evaluation only): one vLLM server on Modal in Halo's vLLM image with our
eval's launch (hermes tool parser, the model's own chat template), serving the base model as ``base`` and the released
adapter as ``ours`` over it.

The context is raised from the eval's 32,768 to ``TAU2_MAX_MODEL_LEN`` (default 131,072) so that no tau2 conversation is
cut; every other flag is the eval's. The server key is read at deploy time from the local file that
``TAU2_SERVER_KEY_FILE`` names (outside the repo) and reaches the server only as a Modal secret; the runner reads the same
file. The adapter is a directory on the Volume (``TAU2_ADAPTER``, default the released M, seed 42, step 40).

    TAU2_SERVER_KEY_FILE=../scratch/10/tau2-server.key MODAL_PROFILE=halo TZ=KST-9 \\
        modal deploy -m scripts.environments.inference.modal_tau2_server
    MODAL_PROFILE=halo TZ=KST-9 modal app stop toolworlds-tau2
"""

import os
import shlex
import subprocess

import modal

from scripts.environments.inference.modal_toolworlds import (
    GPU,
    MOUNT,
    PORT,
    REQUEST_LOG_FLAGS,
    SERVED_NAME,
    VLLM_SERVE,
    _adapter_config,
    _vllm_env,
    vllm_image,
    volume,
)

ADAPTER = os.environ.get("TAU2_ADAPTER", f"{MOUNT}/adapters/08-m-20261204T165055Z/checkpoint-40")
MAX_MODEL_LEN = os.environ.get("TAU2_MAX_MODEL_LEN", "131072")
BASE_NAME, OURS_NAME = "base", "ours"

app = modal.App("toolworlds-tau2")
if modal.is_local():
    with open(os.environ["TAU2_SERVER_KEY_FILE"], encoding="utf-8") as handle:
        server_key = modal.Secret.from_dict({"VLLM_API_KEY": handle.read().strip()})
else:
    server_key = modal.Secret.from_dict({})
tau2_image = vllm_image.env({"TAU2_ADAPTER": ADAPTER, "TAU2_MAX_MODEL_LEN": MAX_MODEL_LEN})


def _command(adapter: str, rank: int) -> list[str]:
    serve = [BASE_NAME if arg == SERVED_NAME else arg for arg in VLLM_SERVE]
    serve[serve.index("--max-model-len") + 1] = MAX_MODEL_LEN
    lora = ["--enable-lora", "--max-lora-rank", str(rank), "--lora-modules", f"{OURS_NAME}={adapter}"]
    return [*serve, *lora, *REQUEST_LOG_FLAGS]


@app.function(
    image=tau2_image,
    gpu=GPU,
    volumes={MOUNT: volume},
    secrets=[server_key],
    timeout=3600,
    max_containers=1,
    scaledown_window=600,
)
@modal.concurrent(max_inputs=256)
@modal.web_server(port=PORT, startup_timeout=1500)
def serve() -> None:
    command = _command(ADAPTER, int(_adapter_config(ADAPTER)["r"]))
    print("vllm launch:", shlex.join(command), flush=True)
    subprocess.Popen(command, env={**_vllm_env(), "HF_HUB_OFFLINE": "1"})
