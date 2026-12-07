"""The demo Space's model server: one vLLM server on Modal in Halo's vLLM image with the eval's launch (hermes tool
parser, the model's own chat template, a 32,768-token context), serving the base model as ``base`` and the released
adapter as ``policy``. At most one container, which stops after ``DEMO_IDLE_SECONDS`` without a request. Modal's proxy
refuses a request without a workspace proxy token (``Modal-Key`` and ``Modal-Secret``) before any container starts. The
server key is read at deploy time from the local file ``DEMO_SERVER_KEY_FILE`` names (outside the repo) and reaches the
server only as a Modal secret; the Space holds it and the proxy token as its own secrets. ``DEMO_GPU`` picks the card.

    DEMO_SERVER_KEY_FILE=../scratch/11/demo-server.key DEMO_GPU=L4 MODAL_PROFILE=halo TZ=KST-9 \\
        modal deploy -m scripts.environments.inference.modal_demo_server
"""

import os
import shlex
import subprocess

import modal

from scripts.environments.inference.modal_toolworlds import (
    MOUNT,
    PORT,
    _adapter_config,
    _vllm_command,
    _vllm_env,
    vllm_image,
    volume,
)

ADAPTER = os.environ.get("DEMO_ADAPTER", f"{MOUNT}/adapters/08-m-20261204T165055Z/checkpoint-40")
GPU = os.environ.get("DEMO_GPU", "L4")
IDLE_SECONDS = int(os.environ.get("DEMO_IDLE_SECONDS", "180"))
APP_NAME = "toolworlds-demo"

app = modal.App(APP_NAME)

if modal.is_local():
    with open(os.environ["DEMO_SERVER_KEY_FILE"], encoding="utf-8") as handle:
        server_key = modal.Secret.from_dict({"VLLM_API_KEY": handle.read().strip()})
else:
    server_key = modal.Secret.from_dict({})

# vLLM's compile cache on the Volume, per card, so a cold start after the first can load the compiled graphs.
demo_image = vllm_image.env(
    {"DEMO_ADAPTER": ADAPTER, "DEMO_GPU": GPU, "VLLM_CACHE_ROOT": f"{MOUNT}/vllm-cache/demo-{GPU.lower()}"}
)


@app.function(
    image=demo_image,
    gpu=GPU,
    volumes={MOUNT: volume},
    secrets=[server_key],
    timeout=3600,
    max_containers=1,
    min_containers=0,
    scaledown_window=IDLE_SECONDS,
)
@modal.concurrent(max_inputs=16)
@modal.web_server(port=PORT, startup_timeout=1200, requires_proxy_auth=True)
def serve() -> None:
    command = _vllm_command(ADAPTER, int(_adapter_config(ADAPTER)["r"]))
    print("vllm launch:", shlex.join(command), flush=True)
    subprocess.Popen(command, env={**_vllm_env(), "HF_HUB_OFFLINE": "1"})
