"""Run a server command until a client releases it, so a GPU job ends when its client is done.

A POST to ``/release`` on the control port stops the command and ends this process with 0; the command ending first
ends it with the command's own code. Anyone who can reach the control port can release the server, so it listens only
inside the job's network group.

    python3 serve_until_released.py --control-port 8001 -- vllm serve <model> ...
"""

import argparse
import http.server
import signal
import subprocess
import sys
import threading


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--control-port", type=int, default=8001, help="port where a client's request releases the server"
    )
    parser.add_argument("command", nargs=argparse.REMAINDER, help="the server command, after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        raise SystemExit("no server command given after --")
    released = threading.Event()

    class Release(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            found = self.path == "/release"
            self.send_response(200 if found else 404)
            self.end_headers()
            if found:
                self.wfile.write(b"released\n")
                released.set()

        def log_message(self, fmt: str, *values) -> None:
            print(f"control: {fmt % values}", flush=True)

    control = http.server.ThreadingHTTPServer(("0.0.0.0", args.control_port), Release)
    threading.Thread(target=control.serve_forever, daemon=True).start()
    server = subprocess.Popen(command)
    print(f"serving until released on port {args.control_port}: pid {server.pid}", flush=True)
    while not released.wait(5):
        if server.poll() is not None:
            print(f"the server command ended first with code {server.returncode}", flush=True)
            return server.returncode
    print("released: stopping the server", flush=True)
    server.send_signal(signal.SIGINT)
    try:
        server.wait(timeout=60)
    except subprocess.TimeoutExpired:
        server.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
