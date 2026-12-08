#!/usr/bin/env bash
# Train the released adapter on one node with two GPUs, from a clean checkout of this branch:
#
#   OPENAI_API_KEY=<key> bash competition/train.sh <output_dir>
#   OPENROUTER_API_KEY=<key> bash competition/train.sh <output_dir>
#
# Halo's vLLM image serves Qwen/Qwen3-4B-Instruct-2507 on GPU 1 and Halo's training image trains the LoRA on GPU 0 with
# competition/configs/08-m.yaml and seed 42, laid out as Halo's docker-compose.vllm.yml lays out a node: both containers
# see every GPU, CUDA_VISIBLE_DEVICES splits them, and they share the host's network and IPC, so the weight sync runs
# over NCCL on the node. The audit judge is gpt-6.1-terra: on OpenAI's API when OPENAI_API_KEY is set (the recipe as
# trained), else through OpenRouter when OPENROUTER_API_KEY is set (08-m-openrouter.yaml, which differs only there).
# A key the shell does not set is read from the checkout's .env, as docker compose reads it (the judge keys and HF_TOKEN
# only). The script pulls both images, waits until the server answers /health and lists the model three times in a row,
# writes everything to <output_dir> (train/ with the checkpoints of steps 20 and 40, server.log, trainer.log), and
# stops the server when the trainer ends; on any exit, a signal included, it stops whichever side is still running.
# Arguments after <output_dir> go to the trainer as --key=value overrides (a smoke: --max_steps=2).
#
# Needs Docker with the NVIDIA runtime and two GPUs of one family, Hopper or Blackwell; HF_TOKEN only while a Hub repo it
# reads is private. The training image follows the compute capability nvidia-smi reports for the two GPUs: Halo's Hopper
# image on 9.x (H100, H200), its Blackwell image on 10.x and 12.x (B200, B300, RTX 6000 PRO); any other GPU stops the
# script. It ran on two H200s and on two B200s, not on H100, B300 or RTX 6000 PRO. TOOLWORLDS_TRAIN_IMAGE=<image> names
# the training image instead and skips that check. SERVER_GPU, TRAINER_GPU, HF_HOME and PORT move the defaults (1, 0,
# ~/.cache/huggingface, 8000). None of these is compose's name, so a node set up for compose runs does not hand its
# values to this one.
# TOOLWORLDS_LAUNCH=process starts both sides as processes of one machine instead of containers: the vllm command of
# Halo's vLLM image on PATH, and this checkout's Python with the training image's packages.
set -euo pipefail

VLLM_IMAGE=public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0
HOPPER_IMAGE=public.ecr.aws/whitecircle/halo:hopper-1.3.0
BLACKWELL_IMAGE=public.ecr.aws/whitecircle/halo:blackwell-1.3.0
MODEL=Qwen/Qwen3-4B-Instruct-2507
SEED=42
ROWS_REPO=chanjoongx/toolworlds-train
ROWS_SHA256=a05ab8ee4797fd34b9e00d4edf5f8171476f2492e2abaeef80e6c40c940bfc37
ROWS=/data/toolworlds/train.records_api.jsonl # the path the recipe's dataset field names
# The released run's server flags (scripts/environments/training/hf_jobs_toolworlds.py VLLM_SERVE; a CPU test keeps the
# two lists equal).
VLLM_ARGS=(
  --host 0.0.0.0
  --port "${PORT:-8000}"
  --dtype auto
  --enable-auto-tool-choice
  --tool-call-parser hermes
  --enable-prefix-caching
  --return-tokens-as-token-ids
  --logprobs-mode processed_logprobs
  --max-model-len 32768
  --weight-transfer-config '{"backend":"nccl"}'
)
# docker-compose.vllm.yml's NCCL settings for a server and a trainer on one node.
NCCL_ENV=(NCCL_DEBUG=WARN NCCL_IB_DISABLE=1 NCCL_NET=Socket NCCL_P2P_LEVEL=NVL "NCCL_SOCKET_IFNAME=^docker,veth")

log() { echo "train.sh $(date -u +%H:%M:%S) $*"; }

# Inside the trainer's container (or process): the rows from the Hub, checked against their sha256, then the trainer.
if [ "${1:-}" = --trainer ]; then
  out=$2 config=$3
  shift 3
  mkdir -p "$out/data" "$(dirname "$ROWS")"
  hf download "$ROWS_REPO" data/train.jsonl --repo-type dataset --local-dir "$out/data" >/dev/null
  cp "$out/data/data/train.jsonl" "$ROWS"
  echo "$ROWS_SHA256  $ROWS" | sha256sum -c -
  log "rows: $(wc -l <"$ROWS") from $ROWS_REPO"
  exec torchrun --nproc_per_node=1 scripts/environments/training/train_toolworlds.py "$config" \
    --rollout_server_url="http://127.0.0.1:${PORT:-8000}" --output_dir="$out/train" --seed="$SEED" "$@"
fi

[ $# -ge 1 ] || { echo "usage: bash competition/train.sh <output_dir> [--key=value ...]" >&2; exit 2; }
mkdir -p "$1"
out=$(cd "$1" && pwd)
shift
[ -z "$(ls -A "$out")" ] || { echo "train.sh: $out is not empty: give an empty or new folder" >&2; exit 2; }
cd "$(dirname "$0")/.."
launch=${TOOLWORLDS_LAUNCH:-docker}
server_gpu=${SERVER_GPU:-1}
trainer_gpu=${TRAINER_GPU:-0}
hf_home=${HF_HOME:-$HOME/.cache/huggingface}
url="http://127.0.0.1:${PORT:-8000}"

env_file_value() { sed -n "s/^$1=//p" .env | tail -n 1 | tr -d '\r' | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/"; }
if [ -f .env ]; then
  for name in OPENAI_API_KEY OPENROUTER_API_KEY HF_TOKEN; do
    if [ -z "${!name:-}" ]; then
      value=$(env_file_value "$name")
      if [ -n "$value" ]; then
        export "$name=$value"
        log "$name read from .env"
      fi
    fi
  done
fi

if [ -n "${OPENAI_API_KEY:-}" ]; then
  config=competition/configs/08-m.yaml judge_key=OPENAI_API_KEY
  log "judge route: OpenAI's API (OPENAI_API_KEY is set), $config"
elif [ -n "${OPENROUTER_API_KEY:-}" ]; then
  config=competition/configs/08-m-openrouter.yaml judge_key=OPENROUTER_API_KEY
  log "judge route: OpenRouter (OPENROUTER_API_KEY is set, OPENAI_API_KEY is not), $config"
else
  echo "train.sh: set OPENAI_API_KEY or OPENROUTER_API_KEY for the audit judge" >&2
  exit 2
fi

# The training image for the two GPUs, or a stop that names the GPUs the script runs on.
if [ -n "${TOOLWORLDS_TRAIN_IMAGE:-}" ]; then
  train_image=$TOOLWORLDS_TRAIN_IMAGE
  log "training image: $train_image (TOOLWORLDS_TRAIN_IMAGE; the GPU check is skipped)"
else
  caps=$(nvidia-smi -i "$server_gpu,$trainer_gpu" --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | tr -d ' \r' |
    paste -sd ' ' -) || caps=""
  train_image=""
  for cap in $caps; do
    case $cap in
      9.*) image=$HOPPER_IMAGE ;;
      10.* | 12.*) image=$BLACKWELL_IMAGE ;;
      *) image="" ;;
    esac
    if [ -z "$image" ] || { [ -n "$train_image" ] && [ "$image" != "$train_image" ]; }; then
      train_image=""
      break
    fi
    train_image=$image
  done
  if [ -z "$train_image" ]; then
    echo "train.sh: GPUs $server_gpu and $trainer_gpu report compute capability '${caps:-none}' to nvidia-smi. The script" \
      "runs on two GPUs of one family: Hopper (9.x: H100, H200) in $HOPPER_IMAGE, or Blackwell (10.x, 12.x: B200, B300," \
      "RTX 6000 PRO) in $BLACKWELL_IMAGE. TOOLWORLDS_TRAIN_IMAGE=<image> names the training image and skips this check." >&2
    exit 2
  fi
  log "training image: $train_image (GPUs $server_gpu and $trainer_gpu report compute capability $caps)"
fi
log "launch: $launch; server on GPU $server_gpu, trainer on GPU $trainer_gpu; outputs in $out; commit ${TOOLWORLDS_COMMIT:-$(git rev-parse HEAD 2>/dev/null || echo unknown)}"

# One side is a container (its id or name) or a process group (its leader's pid): SIGTERM, and SIGKILL after 30 s.
stop_side() {
  if [ "$launch" = docker ]; then
    docker stop -t 30 "$1" >/dev/null 2>&1 || true
  else
    kill -TERM -- "-$1" 2>/dev/null || true
    for _ in $(seq 30); do kill -0 "$1" 2>/dev/null || break; sleep 1; done
    kill -KILL -- "-$1" 2>/dev/null || true
  fi
}
server="" trainer=""
on_exit() {
  if [ -n "$trainer" ]; then
    log "stopping the trainer"
    stop_side "$trainer"
    trainer=""
  fi
  if [ -n "$server" ]; then
    log "stopping the server"
    stop_side "$server"
    server=""
    log "server stopped"
  fi
}
trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

server_alive() {
  if [ "$launch" = docker ]; then
    [ "$(docker inspect -f '{{.State.Running}}' "$server" 2>/dev/null)" = true ]
  else
    kill -0 "$server" 2>/dev/null
  fi
}

if [ "$launch" = docker ]; then
  # Pulled before the clock starts, as compose pulls before it starts a service.
  for image in "$VLLM_IMAGE" "$train_image"; do
    pulled=$(date +%s)
    docker pull -q "$image" >/dev/null
    log "pulled $image in $(($(date +%s) - pulled)) s"
  done
fi

started=$(date +%s)
if [ "$launch" = docker ]; then
  gpu_env=(--gpus all --ipc=host --network host)
  for kv in "${NCCL_ENV[@]}"; do gpu_env+=(-e "$kv"); done
  # The image's ENTRYPOINT is ["vllm", "serve"], so the container takes the model and the flags only.
  server=$(docker run -d --rm --name "toolworlds-vllm-$$" "${gpu_env[@]}" -e CUDA_VISIBLE_DEVICES="$server_gpu" \
    -e VLLM_SERVER_DEV_MODE=1 -e HF_TOKEN -v "$hf_home:/root/.cache/huggingface" \
    "$VLLM_IMAGE" "$MODEL" "${VLLM_ARGS[@]}")
  docker logs -f "$server" >"$out/server.log" 2>&1 &
else
  setsid env "${NCCL_ENV[@]}" CUDA_VISIBLE_DEVICES="$server_gpu" VLLM_SERVER_DEV_MODE=1 \
    vllm serve "$MODEL" "${VLLM_ARGS[@]}" >"$out/server.log" 2>&1 &
  server=$!
fi
log "server starting ($VLLM_IMAGE)"

# Ready when /health answers 200 and /v1/models lists the model three times in a row, 2 s apart; a server that exits
# or is not ready in 20 minutes ends the run.
ready=0
while [ "$ready" -lt 3 ]; do
  server_alive || { log "the server exited before it was ready; last lines of server.log:"; tail -20 "$out/server.log"; exit 1; }
  [ $(($(date +%s) - started)) -lt 1200 ] || { log "the server was not ready after 1200 s"; tail -20 "$out/server.log"; exit 1; }
  if curl -fsS -m 5 "$url/health" >/dev/null 2>&1 && curl -fsS -m 5 "$url/v1/models" 2>/dev/null | grep -q "\"$MODEL\""; then
    ready=$((ready + 1))
  else
    ready=0
  fi
  sleep 2
done
log "server ready after $(($(date +%s) - started)) s"

# The trainer runs in the background and the script waits for it, so a signal reaches the trap at once.
trainer_started=$(date +%s)
set +e
if [ "$launch" = docker ]; then
  trainer="toolworlds-trainer-$$"
  docker run --rm --name "$trainer" "${gpu_env[@]}" --ulimit memlock=-1 --ulimit stack=67108864 \
    --shm-size=16g -e CUDA_VISIBLE_DEVICES="$trainer_gpu" -e "$judge_key" -e HF_TOKEN \
    -e HF_HOME=/root/.cache/huggingface -e HF_DATASETS_CACHE=/root/.cache/huggingface/datasets \
    -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e PORT -e PYTHONPATH=/workspace \
    -v "$PWD:/workspace" -w /workspace -v "$out:$out" -v "$hf_home:/root/.cache/huggingface" \
    "$train_image" bash competition/train.sh --trainer "$out" "$config" "$@" >"$out/trainer.log" 2>&1 &
  trainer_pid=$!
else
  setsid env "${NCCL_ENV[@]}" CUDA_VISIBLE_DEVICES="$trainer_gpu" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    PYTHONPATH="$PWD" bash competition/train.sh --trainer "$out" "$config" "$@" >"$out/trainer.log" 2>&1 &
  trainer_pid=$!
  trainer=$trainer_pid
fi
wait "$trainer_pid"
status=$?
trainer=""
set -e
log "trainer exited with $status after $(($(date +%s) - trainer_started)) s; last lines of trainer.log:"
tail -5 "$out/trainer.log"
exit "$status"
