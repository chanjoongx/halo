#!/usr/bin/env bash
# The dry run of competition/train.sh's docker mode with a stub docker (docker-stub) and a fake server (fake_server.py),
# no GPU: bash run.sh <empty folder> from this folder. The script runs from a copy in <folder>/repo, so the checkout's
# own .env is never read. Cases 1 to 6 are 13b's; 7 to 9 are new: a SIGTERM while the trainer runs, the judge key only
# in .env, and 13b's script (commit 745d36d4) against the stub's reading of the vLLM image's entrypoint.
set -u
here=$(cd "$(dirname "$0")" && pwd); work=$(mkdir -p "$1" && cd "$1" && pwd)
mkdir -p "$work/bin" "$work/repo/competition"; cp "$here/docker-stub" "$work/bin/docker"; cp "$here/fake_server.py" "$work/"
cp "$here/../../train.sh" "$work/repo/competition/train.sh"
git -C "$here" show 745d36d4:competition/train.sh > "$work/repo/competition/train-13b.sh"
export STUB_DIR=$work PATH="$work/bin:$PATH" PORT=8765 HOME=$work/home TOOLWORLDS_COMMIT=dry-run
unset HF_HOME OPENAI_API_KEY OPENROUTER_API_KEY HF_TOKEN
script="$work/repo/competition/train.sh"; cd "$work"
gone() { sleep 1; kill -0 "$(cat "$1.pid")" 2>/dev/null && echo "$1 still running" || echo "$1 gone"; }
OPENAI_API_KEY=x bash "$script" o1 --max_steps=2; echo "case 1, trainer exits 0: exit $?"; ls o1/train; gone server
STUB_TRAINER_EXIT=3 OPENAI_API_KEY=x bash "$script" o2; echo "case 2, trainer exits 3: exit $?"; gone server
(sleep 5; kill "$(cat server.pid)") & STUB_SERVER_DELAY=1000 OPENAI_API_KEY=x bash "$script" o3; echo "case 3, server dies while loading: exit $?"
mkdir -p o4 && touch o4/x && OPENAI_API_KEY=x bash "$script" o4; echo "case 4, folder not empty: exit $?"
OPENROUTER_API_KEY=x bash "$script" o5 2>&1 | grep 'judge route'; echo "case 5, OpenRouter key only"
bash "$script" o6; echo "case 6, no judge key: exit $?"
rm -f trainer.pid; STUB_TRAINER_SECONDS=120 OPENAI_API_KEY=x bash "$script" o7 & pid=$!
for _ in $(seq 100); do [ -s trainer.pid ] && break; sleep 0.2; done; sleep 1; sent=$(date +%s); kill -TERM "$pid"; wait "$pid"
echo "case 7, SIGTERM while the trainer runs: exit $? after $(($(date +%s) - sent)) s"; gone trainer; gone server
printf 'OPENAI_API_KEY=\nOPENROUTER_API_KEY="x"\r\n' > repo/.env; bash "$script" o8 2>&1 | grep -E 'read from|judge route'; echo "case 8, judge key only in .env"; rm repo/.env
OPENAI_API_KEY=x bash repo/competition/train-13b.sh o9 2>&1 | tail -3; echo "case 9, 13b's script: exit ${PIPESTATUS[0]}"
grep -E '^docker (pull|run)' calls.log | head -4
