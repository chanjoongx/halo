#!/usr/bin/env bash
# The general check's server job on Hugging Face Jobs, in Halo's vLLM image, run from the branch's checkout that the
# launcher's job command unpacks (scripts/environments/training/hf_jobs_toolworlds.py, check-server). It serves the base
# as "base" and each adapter of competition/general_check/items.json as a LoRA module of its own name, with the eval
# server's flags (modal_toolworlds.py, VLLM_SERVE), until the client job releases it on port 8001.
#
#   bash scripts/environments/inference/general_check_server.sh <bucket mount>
set -euo pipefail

mount=$1
items=competition/general_check/items.json
mkdir -p /tmp/adapters
# The adapters as 07 and 08 served them: only adapter_config.json and adapter_model.safetensors, checked by sha256.
lora=()
while read -r name adapter model_sha config_sha; do
  mkdir -p "/tmp/adapters/$name"
  cp "$mount/$adapter/adapter_model.safetensors" "$mount/$adapter/adapter_config.json" "/tmp/adapters/$name/"
  printf '%s  %s\n%s  %s\n' "$model_sha" "/tmp/adapters/$name/adapter_model.safetensors" \
    "$config_sha" "/tmp/adapters/$name/adapter_config.json" | sha256sum -c -
  lora+=("$name=/tmp/adapters/$name")
done < <(python3 - "$items" <<'PY'
import json, sys
models = json.load(open(sys.argv[1], encoding="utf-8"))["models"]
for name, m in models.items():
    if "adapter" in m:
        print(name, m["adapter"], m["adapter_model_sha256"], m["adapter_config_sha256"])
PY
)
read -r rank loras < <(python3 -c "import json; s = json.load(open('$items'))['server']; print(s['max_lora_rank'], s['max_loras'])")
echo "server: adapters ${lora[*]}, max rank $rank, max loras $loras"
(while true; do echo "gpu_mem_used_mib $(date -u +%H:%M:%S) $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)"; sleep 60; done) &
exec python3 scripts/environments/inference/serve_until_released.py --control-port 8001 -- \
  vllm serve Qwen/Qwen3-4B-Instruct-2507 --served-model-name base --host 0.0.0.0 --port 8000 --dtype auto \
  --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching --return-tokens-as-token-ids \
  --logprobs-mode processed_logprobs --max-model-len 32768 \
  --enable-lora --max-lora-rank "$rank" --max-loras "$loras" --lora-modules "${lora[@]}"
