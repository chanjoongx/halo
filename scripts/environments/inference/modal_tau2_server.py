"""The agent server for tau2-bench (stage 10, evaluation only): one vLLM server on Modal in Halo's vLLM image with our
eval's launch (hermes tool parser, the model's own chat template), serving the base model as ``base`` and the released
adapter as ``ours`` over it, and with ``TAU2_MP_ADAPTER`` set (stage 10b) a second adapter as ``mp``.

The context is raised from the eval's 32,768 to ``TAU2_MAX_MODEL_LEN`` (default 131,072) so that no tau2 conversation is
cut; every other flag is the eval's. The server key is read at deploy time from the local file that
``TAU2_SERVER_KEY_FILE`` names (outside the repo) and reaches the server only as a Modal secret; the runner reads the same
file. The adapter is a directory on the Volume (``TAU2_ADAPTER``, default the released M, seed 42, step 40).

The endpoint requires Modal's proxy auth, and every runner sends the workspace's proxy token (``tau2_proxy.py``). Never
deploy it without that auth: its address is in the public code, so without it the vLLM server's key alone would guard a
GPU billed to the workspace.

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
MP_ADAPTER = os.environ.get("TAU2_MP_ADAPTER", "")
MAX_MODEL_LEN = os.environ.get("TAU2_MAX_MODEL_LEN", "131072")
BASE_NAME, OURS_NAME, MP_NAME = "base", "ours", "mp"

app = modal.App("toolworlds-tau2")
if modal.is_local():
    with open(os.environ["TAU2_SERVER_KEY_FILE"], encoding="utf-8") as handle:
        server_key = modal.Secret.from_dict({"VLLM_API_KEY": handle.read().strip()})
else:
    server_key = modal.Secret.from_dict({})
tau2_image = vllm_image.env(
    {"TAU2_ADAPTER": ADAPTER, "TAU2_MP_ADAPTER": MP_ADAPTER, "TAU2_MAX_MODEL_LEN": MAX_MODEL_LEN}
)


def _command(adapter: str, rank: int, mp_adapter: str = "") -> list[str]:
    """The eval's launch under the name ``base``; with ``mp_adapter``, both adapters and room for both at once."""
    serve = [BASE_NAME if arg == SERVED_NAME else arg for arg in VLLM_SERVE]
    serve[serve.index("--max-model-len") + 1] = MAX_MODEL_LEN
    lora = ["--enable-lora", "--max-lora-rank", str(rank), "--lora-modules", f"{OURS_NAME}={adapter}"]
    if mp_adapter:
        lora = [*lora, f"{MP_NAME}={mp_adapter}", "--max-loras", "2"]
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
@modal.web_server(port=PORT, startup_timeout=1500, requires_proxy_auth=True)
def serve() -> None:
    rank = max(int(_adapter_config(path)["r"]) for path in (ADAPTER, MP_ADAPTER) if path)
    command = _command(ADAPTER, rank, MP_ADAPTER)
    print("vllm launch:", shlex.join(command), flush=True)
    subprocess.Popen(command, env={**_vllm_env(), "HF_HUB_OFFLINE": "1"})
