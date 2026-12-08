"""Stage 14a: the runners of the tau2 agent server send Modal's proxy headers, and only to it. A local HTTP server stands
in for the endpoints and records each request's headers; nothing is deployed and no key is used. Run in tau2-bench's
venv (litellm and openai), from the repository root:

    <tau2 clone>/.venv/Scripts/python -X utf8 competition/runs/14a-tau2-proxy/check_proxy_headers.py

1. run_tau2.py's TAU2_BOOT (read from the file, run up to the line that starts tau2's command line): litellm calls to a
   ``hosted_vllm/`` model carry the headers, a call to another provider's model does not.
2. The trial runners' client: AsyncOpenAI with ``default_headers=proxy_headers()``, as both runners build it.
3. proxy_headers() refuses an unset token or one without a secret part."""

import ast
import asyncio
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
KEY, SECRET = "wk-fake1", "ws-fake2"
seen = []
REPLY = {
    "id": "x", "object": "chat.completion", "created": 0, "model": "m",
    "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
}  # fmt: skip


class Recorder(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802 - the handler's name
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        seen.append({"path": self.path, "Modal-Key": self.headers.get("Modal-Key"),
                     "Modal-Secret": self.headers.get("Modal-Secret")})  # fmt: skip
        body = json.dumps(REPLY).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}/v1"
checks = []

# 1. The boot code as run_tau2.py passes it, without its last lines (which start tau2's command line).
source = (ROOT / "scripts/environments/inference/run_tau2.py").read_text(encoding="utf-8")
boot = next(
    node.value.value for node in ast.parse(source).body
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "TAU2_BOOT"
)  # fmt: skip
prefix = boot.split("from tau2.cli import main")[0]
os.environ["TAU2_PROXY_HEADERS"] = json.dumps({"Modal-Key": KEY, "Modal-Secret": SECRET})
scope = {}
exec(prefix, scope)  # noqa: S102 - the code under test
import litellm  # noqa: E402

messages = [{"role": "user", "content": "hi"}]
litellm.completion(model="hosted_vllm/ours", api_base=base, api_key="server-key", messages=messages)
litellm.completion(model="openai/simulator", api_base=base, api_key="other-key", messages=messages)
checks.append(("TAU2_PROXY_HEADERS is gone from the environment after the boot", "TAU2_PROXY_HEADERS" not in os.environ))
checks.append(("the agent server's call carries both headers", seen[0]["Modal-Key"] == KEY and seen[0]["Modal-Secret"] == SECRET))
checks.append(("another provider's call carries neither", seen[1]["Modal-Key"] is None and seen[1]["Modal-Secret"] is None))

# 2. The trial runners' client.
from openai import AsyncOpenAI  # noqa: E402

from scripts.environments.inference.tau2_proxy import proxy_headers  # noqa: E402

os.environ["TAU2_PROXY_TOKEN"] = f"{KEY}.{SECRET}\n"
client = AsyncOpenAI(base_url=base, api_key="server-key", timeout=30, default_headers=proxy_headers())
asyncio.run(client.chat.completions.create(model="ours", messages=messages))
checks.append(("the trial client's call carries both headers", seen[2]["Modal-Key"] == KEY and seen[2]["Modal-Secret"] == SECRET))
for line in ("competition/runs/10-trial/run_trial.py", "competition/runs/10b-trial-b/run_trial_b.py"):
    text = (ROOT / line).read_text(encoding="utf-8")
    checks.append((f"{line} builds its client with the headers", "default_headers=proxy_headers()" in text))

# 3. A missing token stops the runner with the reason.
for value in ("", KEY):
    os.environ["TAU2_PROXY_TOKEN"] = value
    try:
        proxy_headers()
        checks.append((f"token {value!r} refused", False))
    except SystemExit as exc:
        checks.append((f"token {value!r} refused: {str(exc)[:60]}...", "TAU2_PROXY_TOKEN" in str(exc)))

server.shutdown()
print(f"requests seen: {len(seen)}")
for name, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'} {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
