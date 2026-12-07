#!/usr/bin/env bash
# The general check's client job on Hugging Face Jobs, in Halo's training image, from the branch's checkout at
# /workspace (scripts/environments/training/hf_jobs_toolworlds.py, check-client). It runs IFEval (lm-eval), GSM8K
# (general_check.py), MMLU (Halo's eval_env.py, exam_qa) and BFCL (bfcl-eval) for every model of
# competition/general_check/items.json against the server job "vllm" of its network group, the three models of a
# benchmark at once, copies the outputs to <output dir> after each benchmark, and releases the server at the end.
# single: the job serves the models itself (general_check_server.sh on this job's GPU), since Hugging Face offers no
# CPU flavor where an H200 runs. dry-run: a mock server inside this job and a few items per benchmark, to test the
# client before a GPU is paid for.
#
#   bash scripts/environments/inference/general_check_client.sh <output dir> [full|single|dry-run]
set -euo pipefail

out=$1
mode=${2:-full}
items=competition/general_check/items.json
work=/tmp/gc
mkdir -p "$work/out/logs" "$work/out/env" "$out"
host="${HF_NETWORK_GROUP_PREFIX:-}vllm"
[ "$mode" = full ] || host=127.0.0.1
base_url="http://$host:8000/v1"
# One value of the items file; a list or a mapping prints as its items (keys) separated by spaces.
setting() { python -c "import json; v = json.load(open('$items'))$1; print(' '.join(v) if isinstance(v, (dict, list)) else v)"; }
models=$(setting "['models']")
conc=$(setting "['generation']['concurrency']")
max_tokens=$(setting "['generation']['max_tokens']")
timeout=$(setting "['generation']['request_timeout']")
bfcl_package=$(setting "['bfcl']['package']")
bfcl_model=$(setting "['bfcl']['model']")
bfcl_categories=$(setting "['bfcl']['categories']" | tr ' ' ',')
failed=0
tool() { env -u PYTHONPATH -u LD_LIBRARY_PATH "$@"; }

save() { cp -r "$work/out/." "$out/" || echo "client: copy to $out failed"; }
release() {
  save
  python - "$host" <<'PY' || true
import sys, urllib.request
request = urllib.request.Request(f"http://{sys.argv[1]}:8001/release", data=b"", method="POST")
with urllib.request.urlopen(request, timeout=30) as reply:
    print("client: server released", reply.status)
PY
}
trap release EXIT

echo "client: mode=$mode out=$out server=$base_url models=[$models] commit=${TOOLWORLDS_COMMIT:-unknown} $(date -u +%H:%M:%S)"
python -c "import halo; print('client: halo from', halo.__file__)"
echo "client: PYTHONPATH=${PYTHONPATH:-} LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}"

# The tools get venvs of their own, apart from Halo's interpreter and from each other: bfcl-eval pins numpy 1.26.4,
# which the pyarrow under lm-eval's datasets refuses. bfcl imports qwen-agent, which imports soundfile without
# declaring it, and reads the tokenizer through transformers, which it does not declare either. The venvs run without
# the image's PYTHONPATH and LD_LIBRARY_PATH (tool), which would load the image's libtorch under the venv's torch.
unset UV_SYSTEM_PYTHON UV_BREAK_SYSTEM_PACKAGES
server_pid=""
if [ "$mode" = single ]; then
  # Halo's vLLM image holds none of Halo's own packages, which MMLU's eval_env.py needs, so the engine comes to this
  # image instead: the vLLM release the image is built on, in a venv of its own, installed beside the client's venvs.
  engine=$(setting "['server']['engine_package']")
  (uv venv -q --python "$(command -v python3)" "$work/vllm" && uv pip install -q --python "$work/vllm/bin/python" "$engine"     && uv pip freeze --python "$work/vllm/bin/python" > "$work/out/env/vllm.txt") > "$work/out/logs/vllm-install.log" 2>&1 &
  engine_install=$!
fi
uv venv -q --python "$(command -v python3)" "$work/lm"
uv pip install -q --python "$work/lm/bin/python" "lm-eval[api,ifeval]==0.4.13"
uv venv -q --python "$(command -v python3)" "$work/bfcl"
uv pip install -q --python "$work/bfcl/bin/python" --torch-backend cpu "$bfcl_package" \
  "transformers==4.57.6" "qwen-agent==0.0.34" "soundfile==0.14.0"
uv pip freeze --python "$work/lm/bin/python" > "$work/out/env/lm-eval.txt"
uv pip freeze --python "$work/bfcl/bin/python" > "$work/out/env/bfcl.txt"
echo "client: venvs ready $(date -u +%H:%M:%S)"

python -m scripts.environments.inference.general_check verify-datasets
python -m scripts.environments.inference.general_check mmlu-rows --out "$work/mmlu.jsonl"
# bfcl requests the model by the folder it reads the tokenizer and config from, so each served name gets a folder.
python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen3-4B-Instruct-2507', allow_patterns=['*.json', 'merges.txt', 'vocab.json'], local_dir='$work/models/base')"
for m in $models; do [ "$m" = base ] || cp -r "$work/models/base" "$work/models/$m"; done

limit=""
if [ "$mode" = dry-run ]; then
  limit=3
  python -m scripts.environments.inference.general_check mock-server --port 8000 > "$work/out/logs/mock.log" 2>&1 &
fi
if [ "$mode" = single ]; then
  wait "$engine_install" || { echo "client: the engine install failed"; tail -20 "$work/out/logs/vllm-install.log"; exit 1; }
  echo "client: engine venv ready $(date -u +%H:%M:%S)"
  # The engine runs without the image's PYTHONPATH and its torch library folders, keeping the driver and CUDA compat
  # folders, and with the two serving settings Halo's vLLM image sets in its environment (Dockerfile.vllm).
  libs=$(printf '%s' "${LD_LIBRARY_PATH:-}" | tr ':' '
' | grep -v 'dist-packages' | paste -sd: -)
  env -u PYTHONPATH LD_LIBRARY_PATH="$libs" PATH="$work/vllm/bin:$PATH" VLLM_USE_V2_MODEL_RUNNER=1     VLLM_ENFORCE_STRICT_TOOL_CALLING=0 bash scripts/environments/inference/general_check_server.sh "${out%/runs/*}"     > "$work/out/logs/server.log" 2>&1 &
  server_pid=$!
  # The server's milestones and errors also go to the job log, which is all that can be read while the job runs.
  tail -F "$work/out/logs/server.log" 2>/dev/null | grep --line-buffered -E     'server:|gpu_mem|Error|error|Traceback|Loading weights|Capturing|compil|Starting vLLM|startup complete|LoRA'     | cut -c1-240 | sed -u 's/^/server log: /' &
fi
# A server in this job is up within minutes or not at all; one in another job may still be pulling its image.
python -m scripts.environments.inference.general_check wait-server --base_url "$base_url"   --seconds "$([ "$mode" = single ] && echo 900 || echo 2400)" &
waiter=$!
while kill -0 "$waiter" 2>/dev/null; do
  if [ -n "$server_pid" ] && ! kill -0 "$server_pid" 2>/dev/null; then
    echo "client: the server ended before it was ready"
    tail -30 "$work/out/logs/server.log" | cut -c1-240
    kill "$waiter"
    exit 1
  fi
  sleep 5
done
wait "$waiter"
echo "client: server ready $(date -u +%H:%M:%S)"

run() {
  local bench=$1 m=$2 dir="$work/out/$1/$2"
  mkdir -p "$dir"
  case $bench in
    ifeval)
      tool "$work/lm/bin/lm_eval" --model local-chat-completions \
        --model_args "model=$m,base_url=$base_url/chat/completions,num_concurrent=$conc,max_retries=3,tokenized_requests=False,timeout=$timeout" \
        --tasks ifeval --apply_chat_template --gen_kwargs "max_gen_toks=$max_tokens,temperature=0" \
        --log_samples --output_path "$dir" --seed "$(setting "['ifeval']['seed']")" ${limit:+--limit $limit} ;;
    gsm8k)
      python -m scripts.environments.inference.general_check gsm8k --base_url "$base_url" --model "$m" \
        --out "$dir/items.jsonl" --concurrency "$conc" ${limit:+--limit $limit} ;;
    mmlu)
      python scripts/environments/inference/eval_env.py --env_type exam_qa --dataset "$work/mmlu.jsonl" --split train \
        --prompt_field question --answer_field answer --context_fields choices --group_by subject --id_field id \
        --base_url "$base_url" --model "$m" --num_examples "${limit:-0}" --temperature 0 --top_p 1.0 \
        --max_tokens "$max_tokens" --request_timeout "$timeout" --max_workers "$conc" \
        --output_path "$dir/results.json" --save_trajectories "$dir/trajectories.jsonl" ;;
    bfcl)
      local ids=""
      if [ -n "$limit" ]; then
        python -c "import json; json.dump({c: [f'{c}_{i}' for i in range($limit)] for c in '$bfcl_categories'.split(',')}, open('$dir/test_case_ids_to_generate.json', 'w'))"
        ids="--run-ids"
      fi
      (cd "$work/models" && BFCL_PROJECT_ROOT="$dir" LOCAL_SERVER_ENDPOINT="$host" LOCAL_SERVER_PORT=8000 \
        tool "$work/bfcl/bin/bfcl" generate --model "$bfcl_model" --test-category "$bfcl_categories" --temperature 0 \
        --num-threads "$conc" --skip-server-setup --local-model-path "$m" $ids)
      BFCL_PROJECT_ROOT="$dir" tool "$work/bfcl/bin/bfcl" evaluate --model "$bfcl_model" --test-category "$bfcl_categories" \
        ${limit:+--partial-eval} ;;
  esac
}

for bench in bfcl mmlu gsm8k ifeval; do
  echo "client: $bench start $(date -u +%H:%M:%S)"
  pids=()
  for m in $models; do
    run "$bench" "$m" > "$work/out/logs/$bench-$m.log" 2>&1 &
    pids+=("$!")
  done
  i=0
  for m in $models; do
    status=0
    wait "${pids[$i]}" || status=$?
    i=$((i + 1))
    [ "$status" = 0 ] || failed=1
    echo "client: $bench $m exit $status $(date -u +%H:%M:%S)"
    grep -E 'gsm8k |prompt_level|inst_level|Wrote per-example|accuracy|success|Traceback|Error' \
      "$work/out/logs/$bench-$m.log" | tail -6 | cut -c1-240 || true
  done
  save
done
echo "client: done, failed=$failed $(date -u +%H:%M:%S)"
exit "$failed"
