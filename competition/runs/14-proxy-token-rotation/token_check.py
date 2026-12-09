"""Requests to the demo endpoint with the deleted token of 13b, the new token of 14 and no token, each read in process
from its file outside the repository and never printed: status codes, times and container counts only."""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

URL = "https://chanjoongx-halo--toolworlds-demo-serve.us-east.modal.run/v1/models"
MODAL = os.path.abspath(os.path.join("halo-private", ".venv", "Scripts", "modal.exe"))


def read_token(path: str) -> dict[str, str]:
    with open(path, encoding="utf-8") as handle:
        token = json.load(handle)
    return {"Modal-Key": token["Modal-Key"], "Modal-Secret": token["Modal-Secret"]}


def containers() -> int:
    out = subprocess.run([MODAL, "container", "list", "--json"], capture_output=True, text=True, encoding="utf-8")
    return len(json.loads(out.stdout or "[]"))


old = read_token("scratch/13b/proxy-token.json")
new = read_token("scratch/14/proxy-token.json")
cases = [
    ("deleted token of 13b, Modal-Key and Modal-Secret", old),
    (
        "deleted token of 13b, Authorization Bearer",
        {"Authorization": f"Bearer {old['Modal-Key']}.{old['Modal-Secret']}"},
    ),
    ("no headers", {}),
    ("new token of 14, Modal-Key and Modal-Secret", new),
]
sys.stdout.write(f"containers before: {containers()}\n")
for name, headers in cases:
    began = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=headers), timeout=900) as reply:
            status = reply.status
    except urllib.error.HTTPError as error:
        status = error.code
    sys.stdout.write(f"{name}: HTTP {status} in {time.monotonic() - began:.1f} s\n")
sys.stdout.write(f"containers after: {containers()}\n")
