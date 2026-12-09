"""Signed-out checks of the public Space, no live episode: runtime at the expected Hub commit, the Hub and app pages,
the first lines and the tabs of the app's config, one sentence in the Writeup tab, and every recorded task against the
committed recorded.json (as check_space does with a token). Prints statuses and counts only.

Usage: python -X utf8 signed_out_check.py <recorded.json> <expected sha> <sentence start>
"""

import json
import os
import sys
import tempfile
import time

os.environ.pop("HF_TOKEN", None)
os.environ["HF_HOME"] = tempfile.mkdtemp()
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

import httpx  # noqa: E402
from gradio_client import Client  # noqa: E402

REPO = "chanjoongx/toolworlds-demo"
HOST = "https://chanjoongx-toolworlds-demo.hf.space"
recorded_path, want_sha, sentence = sys.argv[1], sys.argv[2], sys.argv[3]

began = time.monotonic()
while True:
    runtime = httpx.get(f"https://huggingface.co/api/spaces/{REPO}/runtime", timeout=60).json()
    if runtime.get("stage") == "RUNNING" and (runtime.get("sha") or "").startswith(want_sha):
        break
    if time.monotonic() - began > 900:
        sys.exit(f"not RUNNING at {want_sha} after 900 s: {runtime.get('stage')} {runtime.get('sha')}")
    time.sleep(15)
print("runtime", runtime["stage"], runtime["hardware"], runtime["sha"][:8], f"waited {time.monotonic() - began:.0f} s")
page = httpx.get(f"https://huggingface.co/spaces/{REPO}", follow_redirects=True, timeout=60)
print("hub page", page.status_code, "embeds app host", HOST.split("//")[1] in page.text)
print("app page", httpx.get(HOST + "/", follow_redirects=True, timeout=60).status_code)

client = Client(REPO, token=None, verbose=False)
components = client.config["components"]
marks = [c["props"]["value"] for c in components if c.get("type") == "markdown" and c.get("props", {}).get("value")]
print("first markdown lines 1-2:", marks[0].splitlines()[:2])
print("tabs:", [c["props"].get("label") for c in components if c.get("type") in ("tab", "tabitem")])
print("tabs selected:", [c["props"].get("selected") for c in components if c.get("type") == "tabs"])
print("markdown blocks holding the sentence:", sum(sentence in m for m in marks))

with open(recorded_path, encoding="utf-8") as handle:
    saved = json.load(handle)
success = {(e["id"], e["set"], e["model"]): bool(e["verdict"]["verified_success"]) for e in saved["episodes"]}
expected = {}
for t in saved["tasks"]:
    pair = [success[(t["id"], t["set"], "base")], success[(t["id"], t["set"], "released")]]
    expected.setdefault(f"{t['set']}: {t['kind']}", {})[f"{t['id']}|{t['set']}"] = pair
tasks = matching = empty = 0
for group, items in expected.items():
    client.predict(group, api_name="/pick_group")
    for key, want in items.items():
        tasks += 1
        out = client.predict(key, api_name="/show_recorded")
        shown = ["Verified success: yes" in out[1], "Verified success: yes" in out[3]]
        empty += sum(not out[i].strip() or "No turn yet" in out[i] for i in (2, 4))
        matching += shown == want
print(f"recorded tasks: {matching} of {tasks} match, empty transcripts {empty}")
