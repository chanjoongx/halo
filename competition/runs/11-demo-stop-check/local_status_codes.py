"""Live tab against a local server that answers every request with one HTTP code: the run must end at once."""

import http.server
import os
import sys
import threading
import time

root, code = os.path.abspath(sys.argv[1]), int(sys.argv[2])


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(b"modal-http: app for invoked web endpoint is stopped")

    def log_message(self, *args):
        pass


server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["DEMO_ENDPOINT_URL"] = f"http://127.0.0.1:{server.server_port}"
os.environ["DEMO_ENDPOINT_TOKEN"] = "local-test"
os.chdir(root)
sys.path.insert(0, root)
import app  # noqa: E402

app.WARM_LIMIT_SECONDS = int(os.environ.get("WARM_LIMIT", app.WARM_LIMIT_SECONDS))

began = time.monotonic()
*_, last = app.live("hotel", "open", 5)
print(code, round(time.monotonic() - began, 1), "s |", last[0], "| tabs:", getattr(last[-1], "selected", None))  # noqa: T201
