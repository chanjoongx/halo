#!/usr/bin/env bash
# The dry run of competition/train.sh's docker mode, with 13c's stub docker and fake server and a stub nvidia-smi
# (this folder), no GPU: bash run.sh <empty folder> from this folder. The script runs from a copy in <folder>/repo, so
# the checkout's own .env is never read. Cases 1 to 8 are 13c's (1 to 6 are 13b's; 13c's case 9 checked 13b's script
# and is not repeated). Cases 10 to 16 are new: the training image the script picks from the compute capability the
# two GPUs report, the stop on any other GPU, and the override.
set -u
here=$(cd "$(dirname "$0")" && pwd); work=$(mkdir -p "$1" && cd "$1" && pwd)
mkdir -p "$work/bin" "$work/repo/competition"
cp "$here/../13c-train-sh-dry-run/docker-stub" "$work/bin/docker"; cp "$here/../13c-train-sh-dry-run/fake_server.py" "$work/"
cp "$here/nvidia-smi" "$work/bin/nvidia-smi"
cp "$here/../../train.sh" "$work/repo/competition/train.sh"
export STUB_DIR=$work PATH="$work/bin:$PATH" PORT=8765 HOME=$work/home TOOLWORLDS_COMMIT=dry-run
unset HF_HOME OPENAI_API_KEY OPENROUTER_API_KEY HF_TOKEN TOOLWORLDS_TRAIN_IMAGE STUB_COMPUTE_CAPS
script="$work/repo/competition/train.sh"; cd "$work"
gone() { sleep 1; kill -0 "$(cat "$1.pid")" 2>/dev/null && echo "$1 still running" || echo "$1 gone"; }
pulls() { grep -E '^docker pull' calls.log | tail -2 | tr '\n' ' '; echo; }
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
for caps in "9.0 9.0" "10.0 10.0" "12.0 12.0"; do
  STUB_COMPUTE_CAPS=$caps OPENAI_API_KEY=x bash "$script" "o-${caps// /-}" 2>&1 | grep -E 'training image'
  echo "case 10 to 12, compute capability $caps: exit ${PIPESTATUS[0]}; pulled: $(pulls)"; gone server
done
STUB_COMPUTE_CAPS="8.0 8.0" OPENAI_API_KEY=x bash "$script" o13; echo "case 13, an A100 (8.0): exit $?"
STUB_COMPUTE_CAPS="9.0 10.0" OPENAI_API_KEY=x bash "$script" o14; echo "case 14, a Hopper and a Blackwell GPU: exit $?"
STUB_COMPUTE_CAPS="8.0 8.0" TOOLWORLDS_TRAIN_IMAGE=public.ecr.aws/whitecircle/halo:custom-test OPENAI_API_KEY=x \
  bash "$script" o15 2>&1 | grep -E 'training image'
echo "case 15, the override on an A100: exit ${PIPESTATUS[0]}; pulled: $(pulls)"; gone server
rm "$work/bin/nvidia-smi"; OPENAI_API_KEY=x bash "$script" o16; echo "case 16, no nvidia-smi: exit $?"
cp "$here/nvidia-smi" "$work/bin/nvidia-smi"
SERVER_GPU=3 TRAINER_GPU=2 OPENAI_API_KEY=x bash "$script" o17 >/dev/null 2>&1; echo "case 17, GPUs moved: exit $?"
grep -E '^nvidia-smi' calls.log | tail -1
grep -E '^docker run' calls.log | grep -c -- '--trainer'
