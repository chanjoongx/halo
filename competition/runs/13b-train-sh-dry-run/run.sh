#!/usr/bin/env bash
# The dry run of competition/train.sh's docker mode with a stub docker (docker-stub) and a fake server
# (fake_server.py), no GPU: bash run.sh <empty folder> from this folder.
set -u
here=$(cd "$(dirname "$0")" && pwd); work=$1; mkdir -p "$work/bin"; cp "$here/docker-stub" "$work/bin/docker"; cp "$here/fake_server.py" "$work/"
export STUB_DIR=$work PATH="$work/bin:$PATH" PORT=8765 HOME=$work/home; unset HF_HOME; script="$here/../../train.sh"; cd "$work"
OPENAI_API_KEY=x bash "$script" o1 --max_steps=2; echo "case 1, trainer exits 0: exit $?"; ls o1/train
sleep 1; kill -0 "$(cat server.pid)" 2>/dev/null && echo "server still running" || echo "server gone"
STUB_TRAINER_EXIT=3 OPENAI_API_KEY=x bash "$script" o2; echo "case 2, trainer exits 3: exit $?"
sleep 1; kill -0 "$(cat server.pid)" 2>/dev/null && echo "server still running" || echo "server gone"
(sleep 5; kill "$(cat server.pid)") & STUB_SERVER_DELAY=1000 OPENAI_API_KEY=x bash "$script" o3; echo "case 3, server dies while loading: exit $?"
mkdir -p o4 && touch o4/x && OPENAI_API_KEY=x bash "$script" o4; echo "case 4, folder not empty: exit $?"
OPENROUTER_API_KEY=x bash "$script" o5 2>&1 | grep 'judge route'; echo "case 5, OpenRouter key only"
env -u OPENAI_API_KEY -u OPENROUTER_API_KEY bash "$script" o6; echo "case 6, no judge key: exit $?"
grep '^docker run' calls.log | head -2
