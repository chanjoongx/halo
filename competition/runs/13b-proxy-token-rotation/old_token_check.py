"""Requests to the demo endpoint with the deleted token (read in process, never printed): status codes and times only."""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

URL = "https://chanjoongx-halo--toolworlds-demo-serve.us-east.modal.run/v1/models"
with open("scratch/11b/proxy-token.json", encoding="utf-8") as handle:
    old = json.load(handle)
zero = {"Modal-Key": "wk-" + "0" * 22, "Modal-Secret": "ws-" + "0" * 22}
cases = [
    (
        "deleted token, Modal-Key and Modal-Secret",
        {"Modal-Key": old["Modal-Key"], "Modal-Secret": old["Modal-Secret"]},
    ),
    ("deleted token, Authorization Bearer", {"Authorization": f"Bearer {old['Modal-Key']}:{old['Modal-Secret']}"}),
    ("deleted token, Authorization as stored", {"Authorization": old["Authorization"]}),
    ("all-zero made-up pair of stage 11b", zero),
    ("no headers", {}),
]


def containers() -> int:
    out = subprocess.run(
        [
            os.path.abspath(os.path.join("halo-private", ".venv", "Scripts", "modal.exe")),
            "container",
            "list",
            "--json",
        ],
        capture_output=True,
        text=True,
    )
    return len(json.loads(out.stdout or "[]"))


sys.stdout.write(f"containers before: {containers()}\n")
for name, headers in cases:
    began = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=headers), timeout=60) as reply:
            status, body = reply.status, reply.read(200)
    except urllib.error.HTTPError as error:
        status, body = error.code, error.read(200)
    sys.stdout.write(
        f"{name}: HTTP {status} in {time.monotonic() - began:.1f} s; body: {body.decode('utf-8', 'replace')[:120]}\n"
    )
time.sleep(5)
sys.stdout.write(f"containers after: {containers()}\n")
