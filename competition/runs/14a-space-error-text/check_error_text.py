"""Stage 14a: what a visitor of the Space sees when a model server refuses a run. The Space's app is imported from a
copy of competition/space/ in a temporary folder (with a TOOLWORLDS_COMMIT file, as the staged Space has), against a
fake endpoint that answers every request with HTTP 401; the token has a trailing newline, as a pasted secret can.
Run with the Space's packages (gradio, httpx) from the repository root:

    <Space venv>/python -X utf8 competition/runs/14a-space-error-text/check_error_text.py

Prints each text a visitor can see and exits 1 if one of them holds the endpoint's address, the token, a header name or
a secret name."""

import os
import shutil
import sys
import tempfile
import time
import threading
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[3]
ENDPOINT = "https://fake-owner--fake-demo-serve.example.test"
KEY, SECRET = "wk-fakekey123", "ws-fakesecret456"
FORBIDDEN = ("fake-owner", "example.test", ENDPOINT, KEY, SECRET, "Modal-Key", "Modal-Secret", "DEMO_PROXY_TOKEN",
             "DEMO_ENDPOINT", "http://", "https://")

folder = Path(tempfile.mkdtemp())
for name in ("app.py", "hermes.py", "page.md", "recorded.json"):
    shutil.copy(ROOT / "competition" / "space" / name, folder / name)
(folder / "TOOLWORLDS_COMMIT").write_text("0" * 40 + "\n", encoding="utf-8")
os.environ.update(DEMO_BACKEND="modal", DEMO_ENDPOINT_URL=ENDPOINT, DEMO_PROXY_TOKEN=f"{KEY}.{SECRET}\n")
sys.path[:0] = [str(folder), str(ROOT)]
import app  # noqa: E402

seen = []
transport = httpx.MockTransport(lambda request: httpx.Response(401, json={"detail": "refused"}, request=request))
client = httpx.Client(transport=transport)
httpx.post = lambda url, **kw: client.post(url, json=kw.get("json"), headers=kw.get("headers"))
httpx.get = lambda url, **kw: client.get(url, headers=kw.get("headers"))

checks = [("the token is read without its newline", app.PROXY_KEY == KEY and app.PROXY_SECRET == SECRET)]

# The server is asked until it answers: a 401 ends the wait at once.
failure, ready = [], threading.Event()
app._wait_for_modal(time.monotonic(), ready, failure)
seen.append(("the wait's notice", f"The model server is not answering ({failure[0]})."))
checks.append(("a 401 ends the wait with its status", failure == ["HTTP 401"]))

# A turn sent to the server raises the reply's error; the run's status line and its record show it.
try:
    app._modal_sender([], [])({"messages": [], "model": "policy"})
    raise SystemExit("the fake 401 did not raise")
except httpx.HTTPStatusError as exc:
    error = exc
raw = str(error)
checks.append(("the raw error names the address (what the page must not show)", ENDPOINT in raw))
row = {"id": "fake-task", "kind": "allowed"}
errors = {"base": error, "released": error}
gpu = {"base": [], "released": []}
record = app._record(row, 0, "modal", {}, errors, gpu, 1.0)
seen.append(("the record's error, base", record["models"]["base"]["error"]))
status = app._final("Modal.", row, 0, "modal", {}, errors, gpu, {"base": [], "released": []}, 1.0, "", "")[0]
seen.append(("the status line", status))
checks.append(("the record shows the class and the status", record["models"]["base"]["error"] == "HTTPStatusError (HTTP 401)"))

# A ZeroGPU failure before the fallback: its class only.
zero = RuntimeError(f"quota exceeded, see {ENDPOINT} with Modal-Key {KEY}")
seen.append(("the ZeroGPU note", f"ZeroGPU did not finish the run ({app._error_text(zero)}). "))
checks.append(("a non-HTTP error shows its class only", app._error_text(zero) == "RuntimeError"))

leaks = [(where, word) for where, text in seen for word in FORBIDDEN if word in text]
for where, text in seen:
    print(f"{where}: {text}")
for name, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'} {name}")
print(f"forbidden words in what a visitor sees: {len(leaks)} {leaks}")
shutil.rmtree(folder, ignore_errors=True)
sys.exit(0 if all(ok for _, ok in checks) and not leaks else 1)
