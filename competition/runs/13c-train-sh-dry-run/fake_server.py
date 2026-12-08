"""A stand-in vLLM server for the dry run: after a delay, answers /health and lists the model on /v1/models."""

import http.server
import json
import sys
import time

time.sleep(float(sys.argv[2]))  # a slow start, like a model load


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = (
            b"ok" if self.path == "/health" else json.dumps({"data": [{"id": "Qwen/Qwen3-4B-Instruct-2507"}]}).encode()
        )
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
