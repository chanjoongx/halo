#!/usr/bin/env bash
# The trainer job's work on Hugging Face Jobs, run from the branch's checkout at /workspace, which the launcher's job
# command unpacks from the bucket first (scripts/environments/training/hf_jobs_toolworlds.py). The rollout server is
# the job that claims the alias "vllm" in the same network group.
#
#   bash scripts/environments/training/hf_job_entry.sh template <config> <output_dir>
#   bash scripts/environments/training/hf_job_entry.sh toolworlds <config> <output_dir>
#   bash scripts/environments/training/hf_job_entry.sh speed <config> <output_dir>
#   TOOLWORLDS_ROWS=<file under /outputs> TOOLWORLDS_ROWS_SHA256=<sha256> \
#     bash scripts/environments/training/hf_job_entry.sh pilot <config> <output_dir>
#
# template: Halo's environmental GRPO script on the config. toolworlds: writes the train rows, runs Halo's eval_env.py
# under the config on 5 rows, then trains through the wrapper that registers the environment, into <output_dir>/train.
# speed: the same rows and training, without the eval. pilot: the row file from the bucket, checked against its
# sha256, then the eval on 5 rows and training as toolworlds. TOOLWORLDS_SERVER_URL names the server where no network
# group alias does (the Modal pairs of modal_pairs_toolworlds.py, which relay it to 127.0.0.1:8000).
set -euo pipefail

kind=$1
config=$2
out=$3
server="${TOOLWORLDS_SERVER_URL:-http://${HF_NETWORK_GROUP_PREFIX}vllm:8000}"
model=Qwen/Qwen3-4B-Instruct-2507
rows=/data/toolworlds/train.records_api.jsonl

mkdir -p "$out"
echo "entry: kind=$kind config=$config out=$out server=$server commit=${TOOLWORLDS_COMMIT:-unknown}"
python -c "import halo, toolworlds; print('halo from', halo.__file__, '| toolworlds from', toolworlds.__file__)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
# The server's own answers, read from inside the group before any training process starts.
python - "$server" <<'PY'
import json, sys, urllib.request
url = sys.argv[1]
with urllib.request.urlopen(f"{url}/health", timeout=30) as reply:
    print("server health", reply.status)
with urllib.request.urlopen(f"{url}/v1/models", timeout=30) as reply:
    print("server models", [m["id"] for m in json.load(reply)["data"]])
PY
# One line every 30 s, so the job log holds the GPU memory curve and its peak.
(while true; do echo "gpu_mem_used_mib $(date -u +%H:%M:%S) $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)"; sleep 30; done) &

case "$kind" in
  template)
    torchrun --nproc_per_node=1 scripts/training/grpo/environmental.py "$config" \
      --rollout_server_url="$server" --output_dir="$out"
    ;;
  toolworlds|speed|pilot)
    if [ "$kind" = pilot ]; then
      mkdir -p "$(dirname "$rows")"
      cp "$TOOLWORLDS_ROWS" "$rows"
      echo "$TOOLWORLDS_ROWS_SHA256  $rows" | sha256sum -c -
      wc -l "$rows"
    else
      python -m scripts.environments.preparation.write_toolworlds_tasks --split train --tasks-per-skin 667 \
        --output "$rows"
      mkdir -p "$out/data"
      cp "$rows" "$out/data/"
    fi
    mkdir -p "$out/eval-smoke"
    [ "$kind" = speed ] || python scripts/environments/inference/eval_env_toolworlds.py --training_config "$config" \
      --dataset "$rows" --split train --prompt_field prompt --context_fields vocabulary skin seed params choices \
      --base_url "$server/v1" --model "$model" --num_examples 5 --max_workers 4 \
      --save_trajectories "$out/eval-smoke/trajectories.jsonl" --output_path "$out/eval-smoke/results.json"
    # The trainer refuses a non-empty output_dir, so training gets its own beside the rows and the smoke.
    torchrun --nproc_per_node=1 scripts/environments/training/train_toolworlds.py "$config" \
      --rollout_server_url="$server" --output_dir="$out/train"
    ;;
  *)
    echo "unknown kind: $kind" >&2
    exit 2
    ;;
esac
echo "entry: done"
