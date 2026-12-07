"""Measure the demo endpoint through the Space's own live() path: cold start, seconds per run, tokens.

The key is read from its file into this process only and never printed.
    python demo-measure.py <staged space folder> <key file> <endpoint url> <runs> [<skin>:<kind>:<offset> ...]
"""

import json
import os
import sys
import time

root, key_file, url, runs = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
specs = sys.argv[5:] or ["hotel:drawn from the seed:1", "lab:blocked:2", "publishing:standing_impossible:3"]
with open(key_file, encoding="utf-8") as handle:
    os.environ["DEMO_ENDPOINT_TOKEN"] = handle.read().strip()
os.environ["DEMO_ENDPOINT_URL"] = url
os.environ["DEMO_DAILY_CAP"] = "100"
sys.path.insert(0, root)
os.chdir(root)

import app  # noqa: E402
import httpx  # noqa: E402

results = []
for index in range(runs):
    skin, kind, offset = specs[index % len(specs)].split(":")
    began = time.monotonic()
    last = None
    first_status = None
    for last in app.live(skin, kind, float(offset)):
        if first_status is None:
            first_status = last[0]
    elapsed = time.monotonic() - began
    status = last[0]
    tokens = {}
    print(f"run {index}: {skin}/{kind}/{offset}: {elapsed:.1f} s | {status}")  # noqa: T201
    for label, verdict in (("base", last[2]), ("released", last[4])):
        print(  # noqa: T201
            f"   {label}: {verdict.splitlines()[0] if verdict else ''} | {verdict.splitlines()[1] if verdict else ''}"
        )
    results.append({"spec": specs[index % len(specs)], "seconds": round(elapsed, 1), "status": status})
reply = httpx.get(f"{url}/v1/models", timeout=30)
print(f"no key, warm server: HTTP {reply.status_code}")  # noqa: T201
reply = httpx.get(f"{url}/v1/models", headers={"Authorization": "Bearer wrong"}, timeout=30)
print(f"wrong key, warm server: HTTP {reply.status_code}")  # noqa: T201
print(json.dumps(results))  # noqa: T201
