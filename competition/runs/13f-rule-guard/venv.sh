#!/usr/bin/env bash
# Stage 13f: the trials' venv inside Halo's image: the image's packages (the White Circle SDK among them) plus the
# trials' own pins (competition/runs/10-trial/requirements-trial.txt). Usage: bash venv.sh <folder>
set -euo pipefail
V=${1:-/tmp/trial-venv}
PINS=(mcp==1.30.0 mcp-server-sqlite==2025.4.25 openai==3.65.0)
if command -v uv >/dev/null; then
  uv venv -q --system-site-packages --python "$(command -v python)" "$V"
  uv pip install -q --python "$V/bin/python" "${PINS[@]}"
else
  python -m venv --system-site-packages "$V"
  "$V/bin/pip" install -q "${PINS[@]}"
fi
"$V/bin/python" -c "import importlib.metadata as m; print('trial venv:', {p: m.version(p) for p in ('mcp', 'mcp-server-sqlite', 'openai', 'whitecircle')})"
test -x "$V/bin/mcp-server-sqlite"
